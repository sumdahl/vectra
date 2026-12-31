/* What `shim.c` needs from Linux and macOS. `process_windows.h` has the same functions. */
#include <errno.h>
#include <poll.h>
#include <pthread.h>
#include <sys/resource.h>
#include <time.h>
#include <unistd.h>
#ifdef __linux__
#include <signal.h>
#include <sys/prctl.h>
#endif

static int64_t now_ms(void) {
    struct timespec t;
#ifdef TIME_MONOTONIC
    if (!timespec_get(&t, TIME_MONOTONIC))
#endif
        timespec_get(&t, TIME_UTC);
    return (int64_t)t.tv_sec * 1000 + t.tv_nsec / 1000000;
}

static _Noreturn void end_process(int how) { _exit(how); }

static bool send_all(const char *text, size_t len) {
    while (len > 0) {
        ssize_t n = write(STDOUT_FILENO, text, len);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) return false;
        text += n;
        len -= (size_t)n;
    }
    return true;
}

/* Waits this long, or without an end for -1. Returns early, with true, when Vectra closed its end of the input or is gone. */
static bool vectra_left(int wait_ms) {
    struct pollfd input = {.fd = STDIN_FILENO, .events = POLLIN};
    int ready = poll(&input, 1, wait_ms);
    return ready > 0 || (ready < 0 && errno != EINTR);
}

static void *run_guard(void *run) {
    guard(run);
    return NULL;
}

static bool start_guard(vectra_run *run) {
    pthread_t thread;
    return !pthread_create(&thread, NULL, run_guard, run);
}

static void close_other_files(void) {
#ifdef __linux__
    if (!close_range(3, ~0u, 0)) return;
#endif
    for (int fd = 3, end = (int)sysconf(_SC_OPEN_MAX); fd < end && fd < 65536; fd++) close(fd);
}

/* Lets go of what came from Vectra, before anything is read. */
static bool leave_vectra(void) {
#ifdef __linux__
    /* `guard` does this too, but the system does it even after the engine damaged this process. */
    prctl(PR_SET_PDEATHSIG, SIGKILL);
#endif
    close_other_files();
    if (chdir("/")) return false;
    /* Reads the time zone now, because no file can be opened later. */
    tzset();
    return true;
}

static void limit(int what, rlim_t most) {
    struct rlimit now;
    if (getrlimit(what, &now)) return;
    if (now.rlim_max == RLIM_INFINITY || now.rlim_max > most) now.rlim_max = most;
    now.rlim_cur = now.rlim_max;
    setrlimit(what, &now);
}

/* The engine itself limits its memory, so `max_memory` is only for Windows. */
static bool limit_process(long long seconds, unsigned long long max_memory) {
    (void)max_memory;
    limit(RLIMIT_CORE, 0);
    limit(RLIMIT_FSIZE, 0);
    /* Not 0: `poll` refuses to look at more descriptors than this. The three that are open already use up the numbers below it. */
    limit(RLIMIT_NOFILE, 1);
    limit(RLIMIT_NPROC, 0);
    limit(RLIMIT_CPU, (rlim_t)seconds);
    return true;
}
