#include "shim.h"

#include <quickjs.h>
#include <stdatomic.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

enum { COMPLETE = 0, STOPPED = 1, NO_OUTPUT = 2 };

/* For writing down the results after the script used up its own limits. */
#define EXTRA_MS 500
#define EXTRA_MEMORY (16u * 1024 * 1024)
#define MAX_STACK (256u * 1024)

struct vectra_run {
    int64_t deadline;
    /* Another thread can set this. Everything else belongs to the thread that runs the script. */
    atomic_bool stop;
    int32_t status;
    /* A promise that failed with nothing waiting for it, and why.
       ponytail: only the first one is kept. A list is needed if a script handles it late and a second one fails too. */
    JSValue failed, reason;
    char *out;
    size_t len;
};

/* `#embed` keeps the API in a real JavaScript file. JS_Eval needs a zero at the end. */
static const char API[] = {
#embed "api.js"
    , 0};

static int64_t now_ms(void) {
    struct timespec t;
#ifdef TIME_MONOTONIC
    if (!timespec_get(&t, TIME_MONOTONIC))
#endif
        timespec_get(&t, TIME_UTC);
    return (int64_t)t.tv_sec * 1000 + t.tv_nsec / 1000000;
}

static bool out_of_time(const vectra_run *run) { return atomic_load(&run->stop) || now_ms() >= run->deadline; }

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

static void keep_output(JSContext *ctx, vectra_run *run, JSValueConst text) {
    size_t len;
    const char *s = JS_ToCStringLen(ctx, &len, text);
    if (!s) return;
    if ((run->out = malloc(len + 1))) {
        memcpy(run->out, s, len);
        run->len = len;
    }
    JS_FreeCString(ctx, s);
}

static void execute(JSRuntime *rt, JSContext *ctx, vectra_run *run, const char *code, size_t code_len, const char *input, size_t input_len, uint64_t max_memory) {
    JSValue finish = load_api(ctx, input, input_len);
    if (!JS_IsFunction(ctx, finish)) {
        JS_FreeValue(ctx, finish);
        return;
    }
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

    run->deadline = now_ms() + EXTRA_MS;
    JS_SetMemoryLimit(rt, max_memory + EXTRA_MEMORY);
    JSValue text = JS_Call(ctx, finish, JS_UNDEFINED, 1, (JSValueConst *)&error);
    if (JS_IsString(text)) keep_output(ctx, run, text);
    if (run->out) run->status = in_time ? COMPLETE : STOPPED;
    JS_FreeValue(ctx, text);
    JS_FreeValue(ctx, error);
    JS_FreeValue(ctx, finish);
}

/* JS_Eval reads one byte past the end, which has to be zero. */
static char *with_zero(const uint8_t *text, size_t len) {
    char *copy = malloc(len + 1);
    if (!copy) return NULL;
    if (len) memcpy(copy, text, len);
    copy[len] = 0;
    return copy;
}

vectra_run *vectra_script_open(void) {
    vectra_run *run = calloc(1, sizeof *run);
    if (!run) return NULL;
    atomic_init(&run->stop, false);
    run->status = NO_OUTPUT;
    run->failed = run->reason = JS_UNDEFINED;
    return run;
}

void vectra_script_run(vectra_run *run, const uint8_t *code, size_t code_len, const uint8_t *input, size_t input_len, int64_t timeout_ms, uint64_t max_memory) {
    run->deadline = now_ms() + timeout_ms;
    char *code_text = with_zero(code, code_len);
    JSRuntime *rt = JS_NewRuntime();
    if (rt && code_text) {
        JS_SetMemoryLimit(rt, max_memory);
        JS_SetMaxStackSize(rt, MAX_STACK);
        JS_SetInterruptHandler(rt, interrupt, run);
        JS_SetHostPromiseRejectionTracker(rt, on_rejection, run);
        JSContext *ctx = JS_NewContext(rt);
        if (ctx) {
            execute(rt, ctx, run, code_text, code_len, (const char *)input, input_len, max_memory);
            JS_FreeContext(ctx);
        }
    }
    if (rt) JS_FreeRuntime(rt);
    free(code_text);
}

int32_t vectra_script_status(const vectra_run *run) { return run->status; }

uint64_t vectra_script_len(const vectra_run *run) { return run->len; }

void vectra_script_copy(const vectra_run *run, uint8_t *out, size_t out_len) {
    if (run->len) memcpy(out, run->out, out_len < run->len ? out_len : run->len);
}

void vectra_script_close(vectra_run *run) {
    free(run->out);
    free(run);
}

void vectra_script_stop(vectra_run *run) { atomic_store(&run->stop, true); }
