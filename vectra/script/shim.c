/* Each script runs in a process of its own, because some built-in functions of the engine never look at the clock and running out of
   memory can damage the engine. That process is this same program, started again with one hidden argument. */
#define _GNU_SOURCE
#define _CRT_SECURE_NO_WARNINGS
#include "shim.h"

#include <quickjs.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* How the process ends. `engine.blood` has the same numbers. */
enum { COMPLETE = 0, STOPPED = 1, NO_OUTPUT = 2, OVERTIME = 3 };

/* For writing down the results after the script used up its own limits. */
#define EXTRA_MS 100
#define EXTRA_MEMORY (16u * 1024 * 1024)
/* How much later the whole process ends, when the engine didn't stop by itself. */
#define KILL_MS (EXTRA_MS + 10)
#define MAX_STACK (256u * 1024)
/* What the process needs besides the engine and its input, where the system limits the memory of a process. */
#define OWN_MEMORY (128u * 1024 * 1024)

typedef struct {
    /* The script's own time, and later that for writing its results. The other thread reads it. */
    _Atomic int64_t deadline;
    _Atomic enum { RUNNING, WRITING_RESULTS, SENDING } phase;
    /* A promise that failed with nothing waiting for it, and why.
       ponytail: only the first one is kept. A list is needed if a script handles it late and a second one fails too. */
    JSValue failed, reason;
} vectra_run;

/* `#embed` keeps the API in a real JavaScript file. JS_Eval needs a zero at the end. */
static const char API[] = {
#embed "api.js"
    , 0};

/* Ends the process when the script is stuck inside a built-in function, or when Vectra closed its end of the input or is gone.
   It runs in a thread of its own, so nothing in the script can keep it waiting. */
static void guard(vectra_run *run);

#ifdef _WIN32
#include "process_windows.h"
#else
#include "process_posix.h"
#endif

static bool out_of_time(const vectra_run *run) { return now_ms() >= atomic_load(&run->deadline); }

static int interrupt(JSContext *ctx, void *opaque) {
    (void)ctx;
    return out_of_time(opaque);
}

static void forget_failed(JSContext *ctx, vectra_run *run) {
    JS_FreeValue(ctx, run->failed);
    JS_FreeValue(ctx, run->reason);
    run->failed = run->reason = JS_UNDEFINED;
}

static void on_rejection(JSContext *ctx, JSValueConst promise, JSValueConst reason, bool is_handled, void *opaque) {
    vectra_run *run = opaque;
    if (is_handled) {
        if (JS_IsStrictEqual(ctx, run->failed, promise)) forget_failed(ctx, run);
    } else if (JS_IsUndefined(run->failed)) {
        run->failed = JS_DupValue(ctx, promise);
        run->reason = JS_DupValue(ctx, reason);
    }
}

/* Runs promises until none is ready. Returns whether there was time for all of them.
   Only a failure of the engine itself ends up in `error`. `on_rejection` notes promises that fail. */
static bool run_jobs(JSRuntime *rt, const vectra_run *run, JSValue *error) {
    JSContext *ctx;
    int left;
    while ((left = JS_ExecutePendingJob(rt, &ctx)) != 0) {
        if (out_of_time(run)) return false;
        if (left < 0) {
            *error = JS_GetException(ctx);
            return !out_of_time(run);
        }
    }
    return true;
}

/* The API is a function that takes the input and returns the function that writes the output. */
static JSValue load_api(JSContext *ctx, const char *input, size_t input_len) {
    JSValue make = JS_Eval(ctx, API, sizeof API - 1, "vectra", JS_EVAL_TYPE_GLOBAL);
    if (JS_IsException(make)) return make;
    JSValue arg = JS_NewStringLen(ctx, input, input_len);
    JSValue finish = JS_Call(ctx, make, JS_UNDEFINED, 1, (JSValueConst *)&arg);
    JS_FreeValue(ctx, arg);
    JS_FreeValue(ctx, make);
    return finish;
}

/* Runs the script and sends its results. How the process has to end. The process frees everything, so this doesn't. */
static int run_script(vectra_run *run, const char *code, size_t code_len, const char *input, size_t input_len, uint64_t max_memory) {
    JSRuntime *rt = JS_NewRuntime();
    if (!rt) return NO_OUTPUT;
    JS_SetMemoryLimit(rt, max_memory);
    JS_SetMaxStackSize(rt, MAX_STACK);
    JS_SetInterruptHandler(rt, interrupt, run);
    JS_SetHostPromiseRejectionTracker(rt, on_rejection, run);
    JSContext *ctx = JS_NewContext(rt);
    if (!ctx) return NO_OUTPUT;
    JSValue finish = load_api(ctx, input, input_len);
    if (!JS_IsFunction(ctx, finish)) return NO_OUTPUT;

    JSValue error = JS_UNDEFINED;
    /* With this flag the result is a promise, so that a script can use `await`. */
    JSValue result = JS_Eval(ctx, code, code_len, "script", JS_EVAL_TYPE_GLOBAL | JS_EVAL_FLAG_ASYNC);
    bool in_time = !out_of_time(run) && run_jobs(rt, run, &error);
    if (JS_IsException(result)) {
        JS_FreeValue(ctx, error);
        error = JS_GetException(ctx);
    } else if (JS_IsUndefined(error) && !JS_IsUndefined(run->failed)) {
        error = JS_DupValue(ctx, run->reason);
    } else if (JS_IsUndefined(error) && in_time && JS_PromiseState(ctx, result) == JS_PROMISE_PENDING) {
        JS_ThrowInternalError(ctx, "the script waits for something that never happens");
        error = JS_GetException(ctx);
    }
    forget_failed(ctx, run);
    JS_SetHostPromiseRejectionTracker(rt, NULL, NULL);
    JS_FreeValue(ctx, result);
    if (JS_HasException(ctx)) JS_FreeValue(ctx, JS_GetException(ctx));

    atomic_store(&run->deadline, now_ms() + EXTRA_MS);
    if (in_time) atomic_store(&run->phase, WRITING_RESULTS);
    JS_SetMemoryLimit(rt, max_memory + EXTRA_MEMORY);
    JSValue text = JS_Call(ctx, finish, JS_UNDEFINED, 1, (JSValueConst *)&error);
    size_t len = 0;
    const char *out = JS_IsString(text) ? JS_ToCStringLen(ctx, &len, text) : NULL;
    if (!out) return NO_OUTPUT;
    atomic_store(&run->phase, SENDING);
    if (!send_all(out, len)) return NO_OUTPUT;
    return in_time ? COMPLETE : STOPPED;
}

static void guard(vectra_run *run) {
    for (;;) {
        int phase = atomic_load(&run->phase);
        int64_t left = atomic_load(&run->deadline) + KILL_MS - now_ms();
        if (phase != SENDING && left <= 0) end_process(phase == RUNNING ? OVERTIME : NO_OUTPUT);
        /* The deadline moves when the results are written, so this looks again before the new one can be over. */
        if (vectra_left(phase == SENDING ? -1 : left < EXTRA_MS ? (int)left : EXTRA_MS)) end_process(NO_OUTPUT);
    }
}

/* Reads `len` bytes and adds the zero that JS_Eval needs. */
static char *read_text(size_t len) {
    char *text = malloc(len + 1);
    if (!text || fread(text, 1, len, stdin) != len) return NULL;
    text[len] = 0;
    return text;
}

/* Never returns. The input is one line with the time in milliseconds, the memory in bytes and the two lengths, then the script and
   what api.js gets. */
static _Noreturn void run_and_exit(void) {
    if (!leave_vectra()) end_process(NO_OUTPUT);
    static vectra_run run;
    run.failed = run.reason = JS_UNDEFINED;
    long long time_ms;
    unsigned long long max_memory;
    size_t code_len, input_len;
    if (scanf("%lld %llu %zu %zu", &time_ms, &max_memory, &code_len, &input_len) != 4 || getchar() != '\n') end_process(NO_OUTPUT);
    const char *code = read_text(code_len), *input = read_text(input_len);
    if (!code || !input) end_process(NO_OUTPUT);
    atomic_store(&run.deadline, now_ms() + time_ms);
    if (!start_guard(&run)) end_process(NO_OUTPUT);
    /* The time is the last resort against a script that never ends: the system counts it, whatever happened to the process. */
    if (!limit_process(time_ms / 1000 + 3, max_memory + EXTRA_MEMORY + OWN_MEMORY + code_len + input_len)) end_process(NO_OUTPUT);
    end_process(run_script(&run, code, code_len, input, input_len, max_memory));
}

static bool ready;

bool vectra_script_ready(void) { return ready; }

/* Runs before `main` in every program that has the script engine, so none of them can forget it and open a second window instead.
   The system passes the arguments here on Linux with glibc and on macOS, and Windows keeps them. Elsewhere `ready` stays false, and no
   script runs. */
#ifdef _WIN32
__attribute__((constructor)) static void start(void) {
    int argc = __argc;
    char **argv = __argv;
#else
__attribute__((constructor)) static void start(int argc, char **argv) {
#endif
#if defined(__GLIBC__) || defined(__APPLE__) || defined(_WIN32)
    ready = true;
    if (argc == 2 && argv && !strcmp(argv[1], VECTRA_SCRIPT_ARGUMENT)) run_and_exit();
#else
    (void)argc, (void)argv;
#endif
}
