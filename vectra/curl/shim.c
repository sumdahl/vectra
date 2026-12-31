/* A thin layer over libcurl. Decisions belong in Blood, not here. */
#define _GNU_SOURCE /* For POLLRDHUP. */
#include "shim.h"

#include <curl/curl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#ifndef _WIN32
#include <poll.h>
#endif

typedef struct {
    char *data;
    size_t len, cap;
} buffer;

/* How much of a body that is read in pieces can wait here. libcurl stops reading above it. */
#define WAITING_MAX (1u << 20)

enum { WHOLE, UNDECIDED, IN_PIECES };

struct vectra_curl {
    CURLM *multi;
    int shares_multi; /* It belongs to a vectra_curl_line. */
    CURL *easy;
    struct curl_slist *headers;
    buffer head, body;
    uint64_t max_body;
    int too_large;
    buffer piece;                       /* The part of the body that starts at `piece_at`. */
    uint64_t piece_at, asked_to, total; /* libcurl has asked for everything before `asked_to`. */
    int starved;
    int connected; /* A connection was ready, new or kept, and the request began. */
    int was_closed; /* The server had closed that connection already, so it can't have got the request. */
    int only_once; /* The method may do something twice when it is sent twice (RFC 9110, section 9.2.2). */
    int quiet;                    /* Until the caller does something, nothing that arrives matters. */
    int reading, began, held;     /* `held`: libcurl was told to stop reading. */
    int more_body, said_last;     /* With `more_body`, `piece` has what wasn't sent, from `piece_at` on. */
    long status;                  /* Of the head that arrives now. */
    char *url;    /* As it was given. libcurl's own copy has no password. */
    char *target; /* The part of the URL that was asked for last. */
    char error[CURL_ERROR_SIZE];
};

static void nap(int32_t ms) {
#ifdef _WIN32
    Sleep((DWORD)ms);
#else
    poll(NULL, 0, ms);
#endif
}

void vectra_curl_nap(int32_t ms) { nap(ms); }

int64_t vectra_curl_used_ms(void) {
#ifdef _WIN32
    /* `clock` counts the time that passed there. */
    FILETIME begun, ended, kernel, user;
    if (!GetProcessTimes(GetCurrentProcess(), &begun, &ended, &kernel, &user)) return 0;
    uint64_t all = ((uint64_t)kernel.dwHighDateTime << 32) + kernel.dwLowDateTime + ((uint64_t)user.dwHighDateTime << 32) + user.dwLowDateTime;
    return (int64_t)(all / 10000);
#else
    return (int64_t)clock() / (CLOCKS_PER_SEC / 1000);
#endif
}

static int append(buffer *b, const char *data, size_t len) {
    if (len > b->cap - b->len) {
        size_t cap = b->cap ? b->cap : 16384;
        while (cap - b->len < len) {
            if (cap > SIZE_MAX / 2) return 0;
            cap *= 2;
        }
        char *grown = realloc(b->data, cap);
        if (!grown) return 0;
        b->data = grown;
        b->cap = cap;
    }
    if (len) memcpy(b->data + b->len, data, len);
    b->len += len;
    return 1;
}

static size_t on_header(char *data, size_t size, size_t count, void *user) {
    vectra_curl *x = user;
    size_t len = size * count;
    if (len > 12 && !memcmp(data, "HTTP/", 5)) {
        const char *space = memchr(data, ' ', len);
        x->status = 0;
        for (size_t i = space ? (size_t)(space - data) + 1 : len; i < len && data[i] >= '0' && data[i] <= '9' && x->status < 1000; i++)
            x->status = x->status * 10 + (data[i] - '0');
    }
    /* An interim answer, such as 100, has its own head before the real one. */
    if (len && (data[0] == '\r' || data[0] == '\n') && x->status >= 200) x->began = 1;
    return append(&x->head, data, len) ? len : 0;
}

static size_t on_body(char *data, size_t size, size_t count, void *user) {
    vectra_curl *x = user;
    size_t len = size * count;
    if (x->reading != WHOLE && x->body.len >= WAITING_MAX) {
        x->held = 1;
        return CURL_WRITEFUNC_PAUSE;
    }
    if (x->reading != IN_PIECES && len > x->max_body - x->body.len) {
        x->too_large = 1;
        return CURL_WRITEFUNC_ERROR;
    }
    return append(&x->body, data, len) ? len : CURL_WRITEFUNC_ERROR;
}

static size_t on_piece(char *out, size_t size, size_t count, void *user) {
    vectra_curl *x = user;
    if (x->more_body) {
        size_t rest = x->piece.len - (size_t)x->piece_at, space = size * count;
        if (!rest && x->said_last) return 0;
        if (!rest) {
            x->starved = 1;
            return CURL_READFUNC_PAUSE;
        }
        if (rest > space) rest = space;
        memcpy(out, x->piece.data + x->piece_at, rest);
        x->piece_at += rest;
        return rest;
    }
    if (x->asked_to >= x->total) return 0;
    if (x->asked_to < x->piece_at || x->asked_to - x->piece_at >= x->piece.len) {
        x->starved = 1;
        return CURL_READFUNC_PAUSE;
    }
    size_t from = (size_t)(x->asked_to - x->piece_at), len = x->piece.len - from, room = size * count;
    if (len > room) len = room;
    if (len > x->total - x->asked_to) len = (size_t)(x->total - x->asked_to);
    memcpy(out, x->piece.data + from, len);
    x->asked_to += len;
    return len;
}

/* Whether the other side has closed the connection. libcurl looks for that only about once a second. */
static int is_closed(CURL *easy) {
    curl_socket_t s = CURL_SOCKET_BAD;
    if (curl_easy_getinfo(easy, CURLINFO_ACTIVESOCKET, &s) != CURLE_OK || s == CURL_SOCKET_BAD) return 0;
#ifdef _WIN32
    WSAPOLLFD one = {s, POLLRDNORM, 0};
    return WSAPoll(&one, 1, 0) > 0 && (one.revents & (POLLHUP | POLLERR));
#else
#ifndef POLLRDHUP
#define POLLRDHUP 0 /* macOS says POLLHUP. */
#endif
    struct pollfd one = {s, POLLIN | POLLRDHUP, 0};
    return poll(&one, 1, 0) > 0 && (one.revents & (POLLRDHUP | POLLHUP | POLLERR));
#endif
}

/* libcurl comes here again before it repeats a request, because a kept connection closed without an answer. The server may have got it. */
static int on_connected(void *user, char *to, char *from, int to_port, int from_port) {
    vectra_curl *x = user;
    (void)to, (void)from, (void)to_port, (void)from_port;
    if (x->connected && x->only_once && !x->status && !x->was_closed) return CURL_PREREQFUNC_ABORT;
    x->connected = 1;
    x->was_closed = is_closed(x->easy);
    return CURL_PREREQFUNC_OK;
}

static int can_repeat(const char *method, size_t len) {
    static const char *const all[] = {"GET", "HEAD", "PUT", "DELETE", "OPTIONS", "TRACE", "QUERY"};
    for (size_t i = 0; i < sizeof all / sizeof *all; i++)
        if (len == strlen(all[i]) && !memcmp(method, all[i], len)) return 1;
    return 0;
}

static int on_seek(void *user, curl_off_t to, int origin) {
    vectra_curl *x = user;
    /* What was sent of such a body is gone. */
    if (x->more_body) return CURL_SEEKFUNC_FAIL;
    if (origin != SEEK_SET || to < 0 || (uint64_t)to > x->total) return CURL_SEEKFUNC_FAIL;
    x->asked_to = (uint64_t)to;
    return CURL_SEEKFUNC_OK;
}

static char *text(const uint8_t *data, size_t len) {
    char *copy = malloc(len + 1);
    if (!copy) return NULL;
    if (len) memcpy(copy, data, len);
    copy[len] = 0;
    return copy;
}

static CURLcode set_text(CURL *easy, CURLoption option, const uint8_t *data, size_t len) {
    char *copy = text(data, len);
    if (!copy) return CURLE_OUT_OF_MEMORY;
    CURLcode code = curl_easy_setopt(easy, option, copy);
    free(copy);
    return code;
}

int32_t vectra_curl_init(void) { return (int32_t)curl_global_init(CURL_GLOBAL_DEFAULT); }
void vectra_curl_cleanup(void) { curl_global_cleanup(); }

vectra_curl *vectra_curl_open(const uint8_t *method, size_t method_len, const uint8_t *url, size_t url_len,
                              const uint8_t *body, size_t body_len, const uint8_t *ca, size_t ca_len,
                              int64_t timeout_ms, uint64_t max_body, int32_t verify_tls) {
    vectra_curl *x = calloc(1, sizeof *x);
    if (!x) return NULL;
    x->max_body = max_body;
    x->multi = curl_multi_init();
    x->easy = curl_easy_init();
    CURL *e = x->easy;
    x->url = text(url, url_len);
    int ok = x->multi && e && x->url;
#define SET(option, value) ok = ok && curl_easy_setopt(e, option, value) == CURLE_OK
    SET(CURLOPT_ERRORBUFFER, x->error);
    SET(CURLOPT_URL, x->url);
    SET(CURLOPT_PROTOCOLS_STR, "http,https");
    SET(CURLOPT_REDIR_PROTOCOLS_STR, "http,https");
    SET(CURLOPT_FOLLOWLOCATION, 0L);
    SET(CURLOPT_NOSIGNAL, 1L);
    SET(CURLOPT_TIMEOUT_MS, (long)timeout_ms);
    SET(CURLOPT_CONNECTTIMEOUT_MS, (long)timeout_ms);
    SET(CURLOPT_HTTP_VERSION, (long)CURL_HTTP_VERSION_2TLS);
    SET(CURLOPT_ACCEPT_ENCODING, "");
    SET(CURLOPT_HEADERFUNCTION, on_header);
    SET(CURLOPT_HEADERDATA, x);
    SET(CURLOPT_WRITEFUNCTION, on_body);
    SET(CURLOPT_WRITEDATA, x);
    x->only_once = !can_repeat((const char *)method, method_len);
    SET(CURLOPT_PREREQFUNCTION, on_connected);
    SET(CURLOPT_PREREQDATA, x);
    SET(CURLOPT_SSL_VERIFYPEER, verify_tls ? 1L : 0L);
    SET(CURLOPT_SSL_VERIFYHOST, verify_tls ? 2L : 0L);
    if (body_len) {
        SET(CURLOPT_POSTFIELDSIZE_LARGE, (curl_off_t)body_len);
        SET(CURLOPT_COPYPOSTFIELDS, (const char *)body);
    }
    if (method_len == 4 && !memcmp(method, "HEAD", 4)) SET(CURLOPT_NOBODY, 1L);
    ok = ok && set_text(e, CURLOPT_CUSTOMREQUEST, method, method_len) == CURLE_OK;
#ifdef _WIN32
    /* The TLS library in curl for Windows doesn't know the system's trusted certificates by itself. */
    SET(CURLOPT_SSL_OPTIONS, (long)CURLSSLOPT_NATIVE_CA);
#endif
    if (ca_len) {
        struct curl_blob blob = {(void *)(uintptr_t)ca, ca_len, CURL_BLOB_COPY};
        SET(CURLOPT_CAINFO_BLOB, &blob);
    }
#undef SET
    /* A DNS lookup can't be stopped. Without these, closing waits for it. With them, its thread ends by itself and frees what
     * it holds. libcurl older than 8.20 has only the first. */
    if (ok) curl_easy_setopt(e, CURLOPT_QUICK_EXIT, 1L);
#if LIBCURL_VERSION_NUM >= 0x081400
    if (ok) curl_multi_setopt(x->multi, CURLMOPT_QUICK_EXIT, 1L);
#endif
    if (ok) return x;
    vectra_curl_close(x);
    return NULL;
}

vectra_curl_line *vectra_curl_line_open(void) {
    CURLM *multi = curl_multi_init();
#if LIBCURL_VERSION_NUM >= 0x081400
    if (multi) curl_multi_setopt(multi, CURLMOPT_QUICK_EXIT, 1L);
#endif
    return (vectra_curl_line *)multi;
}

void vectra_curl_line_close(vectra_curl_line *line) { curl_multi_cleanup((CURLM *)line); }

void vectra_curl_use_line(vectra_curl *x, vectra_curl_line *line) {
    if (!x->shares_multi) curl_multi_cleanup(x->multi);
    x->multi = (CURLM *)line;
    x->shares_multi = 1;
}

void vectra_curl_close(vectra_curl *x) {
    if (x->multi && x->easy) curl_multi_remove_handle(x->multi, x->easy);
    curl_easy_cleanup(x->easy);
    if (!x->shares_multi) curl_multi_cleanup(x->multi);
    curl_slist_free_all(x->headers);
    free(x->head.data);
    free(x->body.data);
    free(x->piece.data);
    free(x->url);
    free(x->target);
    free(x);
}

int32_t vectra_curl_add_header(vectra_curl *x, const uint8_t *line, size_t len) {
    char *copy = text(line, len);
    struct curl_slist *headers = copy ? curl_slist_append(x->headers, copy) : NULL;
    free(copy);
    if (!headers) return CURLE_OUT_OF_MEMORY;
    x->headers = headers;
    return CURLE_OK;
}

int32_t vectra_curl_plain_http2(vectra_curl *x) {
    return (int32_t)curl_easy_setopt(x->easy, CURLOPT_HTTP_VERSION, (long)CURL_HTTP_VERSION_2_PRIOR_KNOWLEDGE);
}

int32_t vectra_curl_start(vectra_curl *x) {
    CURLcode code = curl_easy_setopt(x->easy, CURLOPT_HTTPHEADER, x->headers);
    if (code != CURLE_OK) return (int32_t)code;
    return curl_multi_add_handle(x->multi, x->easy) == CURLM_OK ? CURLE_OK : CURLE_FAILED_INIT;
}

int32_t vectra_curl_in_pieces(vectra_curl *x, uint64_t total) {
    if (total > INT64_MAX) return CURLE_FILESIZE_EXCEEDED;
    x->total = total;
    CURLcode code = curl_easy_setopt(x->easy, CURLOPT_POST, 1L);
    if (code == CURLE_OK) code = curl_easy_setopt(x->easy, CURLOPT_POSTFIELDSIZE_LARGE, (curl_off_t)total);
    if (code == CURLE_OK) code = curl_easy_setopt(x->easy, CURLOPT_READFUNCTION, on_piece);
    if (code == CURLE_OK) code = curl_easy_setopt(x->easy, CURLOPT_READDATA, x);
    if (code == CURLE_OK) code = curl_easy_setopt(x->easy, CURLOPT_SEEKFUNCTION, on_seek);
    if (code == CURLE_OK) code = curl_easy_setopt(x->easy, CURLOPT_SEEKDATA, x);
    return (int32_t)code;
}

int64_t vectra_curl_wants(vectra_curl *x) { return x->starved ? (int64_t)x->asked_to : -1; }

int32_t vectra_curl_give(vectra_curl *x, uint64_t at, const uint8_t *data, size_t len) {
    x->piece.len = 0;
    if (!append(&x->piece, (const char *)data, len)) return CURLE_OUT_OF_MEMORY;
    x->piece_at = at;
    x->starved = 0;
    return (int32_t)curl_easy_pause(x->easy, CURLPAUSE_CONT);
}

int32_t vectra_curl_live(vectra_curl *x) {
    x->reading = UNDECIDED;
    /* The caller has its own time limit, because it can change when the answer begins. */
    CURLcode code = curl_easy_setopt(x->easy, CURLOPT_TIMEOUT_MS, 0L);
    /* A proxy's answer to CONNECT isn't the server's. */
    if (code == CURLE_OK) code = curl_easy_setopt(x->easy, CURLOPT_SUPPRESS_CONNECT_HEADERS, 1L);
    return (int32_t)code;
}

int32_t vectra_curl_began(vectra_curl *x) { return x->began; }

static int32_t go_on_reading(vectra_curl *x) {
    if (!x->held) return CURLE_OK;
    x->held = 0;
    return (int32_t)curl_easy_pause(x->easy, CURLPAUSE_CONT);
}

int32_t vectra_curl_read_as(vectra_curl *x, int32_t in_pieces) {
    x->reading = in_pieces ? IN_PIECES : WHOLE;
    return in_pieces ? CURLE_OK : go_on_reading(x);
}

int32_t vectra_curl_taken(vectra_curl *x) {
    x->body.len = 0;
    return go_on_reading(x);
}

int32_t vectra_curl_more_body(vectra_curl *x) {
    int32_t code = vectra_curl_in_pieces(x, 0);
    x->more_body = 1;
    return code ? code : (int32_t)curl_easy_setopt(x->easy, CURLOPT_POSTFIELDSIZE_LARGE, (curl_off_t)-1);
}

int32_t vectra_curl_say(vectra_curl *x, const uint8_t *data, size_t len, int32_t last) {
    if (x->piece_at) {
        x->piece.len -= (size_t)x->piece_at;
        memmove(x->piece.data, x->piece.data + x->piece_at, x->piece.len);
        x->piece_at = 0;
    }
    if (!append(&x->piece, (const char *)data, len)) return CURLE_OUT_OF_MEMORY;
    x->said_last = last;
    if (!x->starved) return CURLE_OK;
    x->starved = 0;
    return (int32_t)curl_easy_pause(x->easy, CURLPAUSE_CONT);
}

/* libcurl waits with select() on macOS, and the system makes such a wait up to five times as long: 60 to 100 ms instead of 20,
 * and about 20 instead of 5 (#116). */
static CURLMcode wait_for_news(vectra_curl *x, int32_t ms) {
#ifdef __APPLE__
    if (ms > 4) ms /= 4;
#endif
    return curl_multi_poll(x->multi, NULL, 0, ms, NULL);
}

void vectra_curl_idle(vectra_curl *x, int32_t ms) {
    if (x->quiet || wait_for_news(x, ms) != CURLM_OK) nap(ms);
}

int32_t vectra_curl_waits_for(vectra_curl *x, int32_t ms, int64_t *out, size_t out_len) {
    long left = -1;
    if (x->quiet) return ms;
    if (x->starved && !x->more_body) return 0;
    if (curl_multi_timeout(x->multi, &left) != CURLM_OK) return -1;
    if (left >= 0 && left < ms) ms = (int32_t)left;
#ifdef _WIN32
    /* Blood's `Poll` takes no sockets of libcurl there. */
    (void)out, (void)out_len;
    return -1;
#else
    fd_set to_read, to_write, broken;
    int last = -1;
    size_t count = 0;
    FD_ZERO(&to_read);
    FD_ZERO(&to_write);
    FD_ZERO(&broken);
    /* libcurl leaves out a socket whose number is too large for an `fd_set`. */
    if (curl_multi_fdset(x->multi, &to_read, &to_write, &broken, &last) != CURLM_OK || last < 0) return -1;
    for (int fd = 0; fd <= last && fd < FD_SETSIZE; fd++) {
        int what = (FD_ISSET(fd, &to_read) ? VECTRA_TO_READ : 0) | (FD_ISSET(fd, &to_write) ? VECTRA_TO_WRITE : 0);
        if (!what) continue;
        if (count == out_len) return -1;
        out[count++] = (int64_t)fd * 4 + what;
    }
    return ms;
#endif
}

int32_t vectra_curl_step(vectra_curl *x) {
    int running = 0, left = 0, was_held = x->held;
    /* While sending is paused, libcurl 8.5 doesn't send what it still has of the last part over TLS. Asking again for more makes it do that. */
    if (x->more_body && x->starved) {
        x->starved = 0;
        if (curl_easy_pause(x->easy, CURLPAUSE_CONT) != CURLE_OK) return CURLE_FAILED_INIT;
    }
    if (curl_multi_perform(x->multi, &running) != CURLM_OK) return CURLE_FAILED_INIT;
    /* While receiving is paused, libcurl 8.5 still wakes up for what the server sends, again and again. A caller that made
     * no room since the last step has none. */
    x->quiet = !running || (was_held && x->held);
    if (running) return -1;
    CURLMsg *message = curl_multi_info_read(x->multi, &left);
    return message && message->msg == CURLMSG_DONE ? (int32_t)message->data.result : CURLE_FAILED_INIT;
}

void vectra_curl_result(vectra_curl *x, int64_t *out, size_t out_len) {
    static const CURLINFO times[] = {CURLINFO_NAMELOOKUP_TIME_T, CURLINFO_CONNECT_TIME_T, CURLINFO_APPCONNECT_TIME_T,
                                     CURLINFO_STARTTRANSFER_TIME_T, CURLINFO_TOTAL_TIME_T};
    if (out_len < VECTRA_RESULT_COUNT) return;
    long number = 0;
    curl_easy_getinfo(x->easy, CURLINFO_RESPONSE_CODE, &number);
    out[VECTRA_STATUS] = number;
    number = 0;
    curl_easy_getinfo(x->easy, CURLINFO_HTTP_VERSION, &number);
    out[VECTRA_VERSION] = number;
    for (size_t i = 0; i < sizeof times / sizeof *times; i++) {
        curl_off_t time = 0;
        curl_easy_getinfo(x->easy, times[i], &time);
        out[VECTRA_DNS + i] = time;
    }
    out[VECTRA_TOO_LARGE] = x->too_large;
    curl_off_t received = 0;
    curl_easy_getinfo(x->easy, CURLINFO_SIZE_DOWNLOAD_T, &received);
    out[VECTRA_RECEIVED] = received;
    out[VECTRA_UNSENT] = (int64_t)(x->total - x->asked_to);
    long opened = 0;
    curl_easy_getinfo(x->easy, CURLINFO_NUM_CONNECTS, &opened);
    out[VECTRA_KEPT] = x->connected && !opened;
}

int32_t vectra_curl_connect_only(vectra_curl *x) {
    CURLcode code = curl_easy_setopt(x->easy, CURLOPT_CONNECT_ONLY, 1L);
    /* HTTP/2 has another way to open a WebSocket. */
    if (code == CURLE_OK) code = curl_easy_setopt(x->easy, CURLOPT_HTTP_VERSION, (long)CURL_HTTP_VERSION_1_1);
    /* A proxy must pass the bytes on as they are. */
    if (code == CURLE_OK) code = curl_easy_setopt(x->easy, CURLOPT_HTTPPROXYTUNNEL, 1L);
    return (int32_t)code;
}

int64_t vectra_curl_read(vectra_curl *x, uint8_t *out, size_t out_len) {
    size_t got = 0;
    CURLcode code = curl_easy_recv(x->easy, out, out_len, &got);
    if (code == CURLE_AGAIN) return 0;
    if (code != CURLE_OK) return -2;
    return got ? (int64_t)got : -1;
}

int64_t vectra_curl_write(vectra_curl *x, const uint8_t *data, size_t len) {
    size_t sent = 0;
    CURLcode code = curl_easy_send(x->easy, data, len, &sent);
    return code == CURLE_OK || code == CURLE_AGAIN ? (int64_t)sent : -2;
}

int32_t vectra_curl_socket(vectra_curl *x) {
#ifndef _WIN32
    curl_socket_t socket = CURL_SOCKET_BAD;
    if (curl_easy_getinfo(x->easy, CURLINFO_ACTIVESOCKET, &socket) == CURLE_OK && socket != CURL_SOCKET_BAD) return (int32_t)socket;
#else
    (void)x;
#endif
    return -1;
}

int32_t vectra_curl_wait(vectra_curl *x, int32_t to_read, int32_t to_write, int32_t wait_ms) {
    curl_socket_t socket = CURL_SOCKET_BAD;
    if (curl_easy_getinfo(x->easy, CURLINFO_ACTIVESOCKET, &socket) != CURLE_OK || socket == CURL_SOCKET_BAD) return -2;
    struct curl_waitfd fd = {socket, (short)((to_read ? CURL_WAIT_POLLIN : 0) | (to_write ? CURL_WAIT_POLLOUT : 0)), 0};
    return curl_multi_poll(x->multi, &fd, 1, wait_ms, NULL) == CURLM_OK ? 0 : -2;
}

/* Joins what libcurl found in the URL, as `first`, `between` and `second`. Without `first` the text is empty. */
static char *joined(char *first, const char *between, char *second) {
    size_t a = first ? strlen(first) : 0, b = second ? strlen(between) : 0, c = second ? strlen(second) : 0;
    char *out = calloc(1, a + b + c + 1);
    if (out && first) {
        memcpy(out, first, a);
        if (second) {
            memcpy(out + a, between, b);
            memcpy(out + a + b, second, c);
        }
    }
    curl_free(first);
    curl_free(second);
    return out;
}

int32_t vectra_curl_use_certificate(vectra_curl *x, const uint8_t *cert, size_t cert_len, const uint8_t *key, size_t key_len,
                                    const uint8_t *password, size_t password_len, int32_t is_pem) {
    const char *kind = is_pem ? "PEM" : "P12";
    struct curl_blob c = {(void *)cert, cert_len, CURL_BLOB_COPY}, k = {(void *)key, key_len, CURL_BLOB_COPY};
    CURLcode code = curl_easy_setopt(x->easy, CURLOPT_SSLCERT_BLOB, &c);
    if (code == CURLE_OK) code = curl_easy_setopt(x->easy, CURLOPT_SSLCERTTYPE, kind);
    if (code == CURLE_OK && key_len) code = curl_easy_setopt(x->easy, CURLOPT_SSLKEY_BLOB, &k);
    if (code == CURLE_OK && key_len) code = curl_easy_setopt(x->easy, CURLOPT_SSLKEYTYPE, kind);
    /* Without a password, the TLS library could ask for it on the terminal. */
    if (code == CURLE_OK) code = set_text(x->easy, CURLOPT_KEYPASSWD, password, password_len);
    return (int32_t)code;
}

static char *target_of(vectra_curl *x, int32_t part) {
    char *first = NULL, *second = NULL;
    CURLU *parsed = curl_url();
    if (parsed && curl_url_set(parsed, CURLUPART_URL, x->url, 0) == CURLUE_OK) {
        if (part == 4) {
            unsigned int as_sent = 0;
#ifdef CURLU_PUNYCODE
            as_sent = CURLU_PUNYCODE;
#endif
            curl_url_get(parsed, CURLUPART_HOST, &first, as_sent);
            curl_url_get(parsed, CURLUPART_PORT, &second, CURLU_NO_DEFAULT_PORT);
        } else if (part == 5) {
            curl_url_get(parsed, CURLUPART_PATH, &first, 0);
            curl_url_get(parsed, CURLUPART_QUERY, &second, 0);
        } else {
            curl_url_get(parsed, CURLUPART_USER, &first, CURLU_URLDECODE);
            curl_url_get(parsed, CURLUPART_PASSWORD, &second, CURLU_URLDECODE);
        }
    }
    curl_url_cleanup(parsed);
    return joined(first, part == 5 ? "?" : ":", second);
}

static buffer part_of(vectra_curl *x, int32_t part) {
    if (part == 0) return x->head;
    if (part == 1) return x->body;
    if (part == 7) {
        const char *tls = curl_version_info(CURLVERSION_NOW)->ssl_version;
        size_t size = tls ? strlen(tls) : 0;
        return (buffer){(char *)tls, size, size};
    }
    if (part >= 4) {
        free(x->target);
        x->target = target_of(x, part);
        size_t size = x->target ? strlen(x->target) : 0;
        return (buffer){x->target, size, size};
    }
    char *found = x->error;
    if (part == 3 && (curl_easy_getinfo(x->easy, CURLINFO_REDIRECT_URL, &found) != CURLE_OK || !found)) return (buffer){0};
    size_t len = strlen(found);
    return (buffer){found, len, len};
}

uint64_t vectra_curl_len(vectra_curl *x, int32_t part) { return part_of(x, part).len; }

void vectra_curl_copy(vectra_curl *x, int32_t part, uint8_t *out, size_t out_len) {
    buffer b = part_of(x, part);
    size_t len = b.len < out_len ? b.len : out_len;
    if (len) memcpy(out, b.data, len);
}

/* It is under the Mozilla Public License 2.0, which its first lines say. */
static const uint8_t suffixes[] = {
#embed "public_suffix_list.dat"
};

size_t vectra_curl_suffixes_len(void) { return sizeof suffixes; }

void vectra_curl_suffixes_copy(uint8_t *out, size_t out_len) {
    memcpy(out, suffixes, out_len < sizeof suffixes ? out_len : sizeof suffixes);
}
