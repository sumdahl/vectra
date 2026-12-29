/* What `shim.c` needs from Windows. `process_posix.h` has the same functions.
   Blood starts the process suspended, with only its three streams, in a job that ends it when Vectra lets go of the job or is gone.
   The rest is here. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <fcntl.h>
#include <io.h>

static int64_t now_ms(void) { return (int64_t)GetTickCount64(); }

/* Not `_exit`, which waits for locks that a stuck script may hold. */
static _Noreturn void end_process(int how) {
    TerminateProcess(GetCurrentProcess(), (UINT)how);
    abort();
}

static bool send_all(const char *text, size_t len) {
    while (len > 0) {
        DWORD n = 0;
        if (!WriteFile(GetStdHandle(STD_OUTPUT_HANDLE), text, len < 1u << 20 ? (DWORD)len : 1u << 20, &n, NULL) || n == 0) return false;
        text += n;
        len -= n;
    }
    return true;
}

/* Waits this long, but at most about 10 ms, because Windows can't wait for the end of a pipe. True when Vectra closed its end of the input
   or is gone. */
static bool vectra_left(int wait_ms) {
    DWORD more = 0;
    if (!PeekNamedPipe(GetStdHandle(STD_INPUT_HANDLE), NULL, 0, NULL, &more, NULL) || more > 0) return true;
    Sleep(wait_ms >= 0 && wait_ms < 10 ? (DWORD)wait_ms : 10);
    return false;
}

static DWORD WINAPI run_guard(void *run) {
    guard(run);
    return 0;
}

static bool start_guard(vectra_run *run) {
    HANDLE thread = CreateThread(NULL, 0, run_guard, run, 0, NULL);
    return thread && CloseHandle(thread);
}

/* Lets go of what came from Vectra, before anything is read. */
static bool leave_vectra(void) {
    /* A crash ends the process at once, without a window that asks what to do. */
    SetErrorMode(SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX | SEM_NOOPENFILEERRORBOX);
    /* Windows gave the process a console of its own that nobody sees, with another process behind it. Its streams aren't part of that. */
    FreeConsole();
    if (_setmode(_fileno(stdin), _O_BINARY) == -1) return false;
    wchar_t system[MAX_PATH];
    UINT len = GetSystemDirectoryW(system, MAX_PATH);
    return len > 0 && len < MAX_PATH && SetCurrentDirectoryW(system);
}

/* Takes away the right to write to files and other things of the user. It can't be taken back. */
static bool lower_rights(void) {
    SID lowest = {SID_REVISION, 1, SECURITY_MANDATORY_LABEL_AUTHORITY, {SECURITY_MANDATORY_UNTRUSTED_RID}};
    TOKEN_MANDATORY_LABEL label = {{&lowest, SE_GROUP_INTEGRITY}};
    HANDLE token;
    if (!OpenProcessToken(GetCurrentProcess(), TOKEN_ADJUST_DEFAULT, &token)) return false;
    bool done = SetTokenInformation(token, TokenIntegrityLevel, &label, sizeof label);
    CloseHandle(token);
    return done;
}

/* The process puts itself in a second job, inside the one from Blood. Without a handle to that job, nothing in here can change it again. */
static bool limit_process(long long seconds, unsigned long long max_memory) {
    JOBOBJECT_EXTENDED_LIMIT_INFORMATION most = {
        .BasicLimitInformation = {
            .LimitFlags = JOB_OBJECT_LIMIT_ACTIVE_PROCESS | JOB_OBJECT_LIMIT_PROCESS_MEMORY | JOB_OBJECT_LIMIT_PROCESS_TIME |
                          JOB_OBJECT_LIMIT_DIE_ON_UNHANDLED_EXCEPTION,
            .ActiveProcessLimit = 1,
            .PerProcessUserTimeLimit.QuadPart = seconds * 10000000,
        },
        .ProcessMemoryLimit = (SIZE_T)max_memory,
    };
    HANDLE job = CreateJobObjectW(NULL, NULL);
    if (!job) return false;
    bool done = SetInformationJobObject(job, JobObjectExtendedLimitInformation, &most, sizeof most) &&
                AssignProcessToJobObject(job, GetCurrentProcess());
    CloseHandle(job);
    return done && lower_rights();
}
