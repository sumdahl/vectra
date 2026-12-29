"""Looks into another process on Windows, for test_script_process.py. Python has nothing of its own for this."""
import ctypes, msvcrt, os
from ctypes import wintypes as w

kernel = ctypes.WinDLL("kernel32", use_last_error=True)
ntdll = ctypes.WinDLL("ntdll")
ALL_ACCESS, SAME_ACCESS, SNAP_PROCESS = 0x1FFFFF, 2, 2
DISK, PIPE = 1, 3
ACCESS_VIOLATION = 0xC0000005


class Entry(ctypes.Structure):
    _fields_ = [("size", w.DWORD), ("usage", w.DWORD), ("pid", w.DWORD), ("heap", ctypes.c_size_t), ("module", w.DWORD), ("threads", w.DWORD),
                ("parent", w.DWORD), ("priority", w.LONG), ("flags", w.DWORD), ("name", w.WCHAR * 260)]


def _declare(function, result, *arguments):
    function.restype, function.argtypes = result, arguments


for _name, _result, *_arguments in [
    ("OpenProcess", w.HANDLE, w.DWORD, w.BOOL, w.DWORD), ("CloseHandle", w.BOOL, w.HANDLE), ("GetCurrentProcess", w.HANDLE),
    ("K32GetProcessMemoryInfo", w.BOOL, w.HANDLE, ctypes.c_void_p, w.DWORD), ("WaitForSingleObject", w.DWORD, w.HANDLE, w.DWORD), ("TerminateProcess", w.BOOL, w.HANDLE, w.UINT),
    ("CreateToolhelp32Snapshot", w.HANDLE, w.DWORD, w.DWORD), ("Process32FirstW", w.BOOL, w.HANDLE, ctypes.c_void_p),
    ("Process32NextW", w.BOOL, w.HANDLE, ctypes.c_void_p), ("GetFileType", w.DWORD, w.HANDLE),
    ("ReadProcessMemory", w.BOOL, w.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p),
    ("DuplicateHandle", w.BOOL, w.HANDLE, w.HANDLE, w.HANDLE, ctypes.c_void_p, w.DWORD, w.BOOL, w.DWORD),
    ("GetFinalPathNameByHandleW", w.DWORD, w.HANDLE, w.LPWSTR, w.DWORD, w.DWORD),
]:
    _declare(getattr(kernel, _name), _result, *_arguments)
_declare(ntdll.NtQueryInformationProcess, w.LONG, w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.ULONG, ctypes.c_void_p)
_declare(ntdll.NtQueryObject, w.LONG, w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.ULONG, ctypes.c_void_p)


def inheritable(file):
    handle = msvcrt.get_osfhandle(file.fileno())
    os.set_handle_inheritable(handle, True)
    return handle


def peak_memory(handle):
    """The most memory that a process had, in bytes, also after it ended."""
    counters = (ctypes.c_size_t * 9)()  # Two 32-bit numbers, and then the peak.
    assert kernel.K32GetProcessMemoryInfo(int(handle), counters, ctypes.sizeof(counters)), ctypes.WinError(ctypes.get_last_error())
    return counters[1]


def children(pid):
    snapshot, entry, found = kernel.CreateToolhelp32Snapshot(SNAP_PROCESS, 0), Entry(), []
    entry.size = ctypes.sizeof(entry)
    more = kernel.Process32FirstW(snapshot, ctypes.byref(entry))
    while more:
        # A console brings its own conhost.exe.
        if entry.parent == pid and entry.name.lower() != "conhost.exe":
            found.append(entry.pid)
        more = kernel.Process32NextW(snapshot, ctypes.byref(entry))
    kernel.CloseHandle(snapshot)
    return found


def _told(handle, what):
    """The name (1) or the kind (2) of what a handle belongs to."""
    data = ctypes.create_string_buffer(2048)
    if ntdll.NtQueryObject(handle, what, data, 2048, None) != 0:
        return "?"
    size, start = int.from_bytes(data.raw[:2], "little"), int.from_bytes(data.raw[8:16], "little") - ctypes.addressof(data)
    return data.raw[start:start + size].decode("utf-16-le") if size else ""


class Process:
    """Holds the process open, so that its id can't go to another one."""

    def __init__(self, pid):
        self.handle = kernel.OpenProcess(ALL_ACCESS, False, pid)
        assert self.handle, ctypes.WinError(ctypes.get_last_error())

    def is_running(self):
        return kernel.WaitForSingleObject(self.handle, 0) != 0

    def end(self, code):
        assert kernel.TerminateProcess(self.handle, code), ctypes.WinError(ctypes.get_last_error())

    def _read(self, address, size):
        data = ctypes.create_string_buffer(size)
        assert kernel.ReadProcessMemory(self.handle, address, data, size, None), ctypes.WinError(ctypes.get_last_error())
        return data.raw

    def _number(self, address, size=8):
        return int.from_bytes(self._read(address, size), "little")

    def _text(self, address):
        return self._read(self._number(address + 8), self._number(address, 2)).decode("utf-16-le")

    def start_values(self):
        """The arguments, the working folder and the environment, where 64-bit Windows keeps them for each process."""
        basic = (ctypes.c_size_t * 6)()
        assert ntdll.NtQueryInformationProcess(self.handle, 0, basic, ctypes.sizeof(basic), None) == 0
        values = self._number(basic[1] + 0x20)
        return self._text(values + 0x70), self._text(values + 0x38), self._read(self._number(values + 0x80), self._number(values + 0x3F0))

    def _handles(self):
        """The kind and a copy of each open handle. The caller only looks at the copies, and they close when this program ends."""
        found = []
        for value in range(4, 8192, 4):
            copy = w.HANDLE()
            if not kernel.DuplicateHandle(self.handle, value, kernel.GetCurrentProcess(), ctypes.byref(copy), 0, False, SAME_ACCESS):
                continue
            found.append((_told(copy, 2), copy))
        return found

    def files(self):
        """The path of each open file, the name of each device, and "pipe"."""
        found = []
        for kind, copy in self._handles():
            if kind != "File":
                continue
            what = kernel.GetFileType(copy)
            if what == DISK:
                path = ctypes.create_unicode_buffer(1024)
                kernel.GetFinalPathNameByHandleW(copy, path, 1024, 0)
                found.append(path.value.removeprefix("\\\\?\\"))
            else:
                # Asking for the name of a pipe can wait forever.
                found.append("pipe" if what == PIPE else _told(copy, 1))
        return found

    def integrity(self):
        """0 for a process that may not write to anything of the user."""
        advapi, token = ctypes.WinDLL("advapi32", use_last_error=True), w.HANDLE()
        _declare(advapi.OpenProcessToken, w.BOOL, w.HANDLE, w.DWORD, ctypes.c_void_p)
        _declare(advapi.GetTokenInformation, w.BOOL, w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD, ctypes.c_void_p)
        assert advapi.OpenProcessToken(self.handle, 8, ctypes.byref(token)), ctypes.WinError(ctypes.get_last_error())
        data, size = ctypes.create_string_buffer(256), w.DWORD()
        assert advapi.GetTokenInformation(token, 25, data, 256, ctypes.byref(size)), ctypes.WinError(ctypes.get_last_error())
        # A pointer to the identifier, whose last number is the level. This one has exactly one number, 8 bytes in.
        start = int.from_bytes(data.raw[:8], "little") - ctypes.addressof(data)
        return int.from_bytes(data.raw[start + 8:start + 12], "little")
