#ifndef VECTRA_CURL_SHIM_H
#define VECTRA_CURL_SHIM_H

#include <stddef.h>
#include <stdint.h>

/* One exchange. It owns every byte it is given or receives, and is used by one thread at a time. */
typedef struct vectra_curl vectra_curl;

/* What vectra_curl_result writes, in this order. Times are microseconds since the start. VECTRA_RECEIVED is the
   size of the body before it is decompressed. VECTRA_UNSENT is how much of a body in pieces libcurl hasn't asked for. VECTRA_KEPT is 1 when it used a connection
   that was open before. */
enum { VECTRA_STATUS, VECTRA_VERSION, VECTRA_DNS, VECTRA_CONNECT, VECTRA_TLS, VECTRA_FIRST_BYTE, VECTRA_TOTAL,
       VECTRA_TOO_LARGE, VECTRA_RECEIVED, VECTRA_UNSENT, VECTRA_KEPT, VECTRA_RESULT_COUNT };

int32_t vectra_curl_init(void);
void vectra_curl_cleanup(void);

/* The public suffix list, as publicsuffix.org writes it. `out` has room for vectra_curl_suffixes_len() bytes. */
size_t vectra_curl_suffixes_len(void);
void vectra_curl_suffixes_copy(uint8_t *out, size_t out_len);

vectra_curl *vectra_curl_open(const uint8_t *method, size_t method_len, const uint8_t *url, size_t url_len,
                              const uint8_t *body, size_t body_len, const uint8_t *ca, size_t ca_len,
                              int64_t timeout_ms, uint64_t max_body, int32_t verify_tls);
void vectra_curl_close(vectra_curl *x);

/* Connections that stay open between exchanges, for one exchange at a time. libcurl doesn't always notice that two exchanges differ in
 * who sends them (CVE-2026-8932), so the caller uses a line only for the same sender. Call `use_line` before `start`, and close every
 * exchange before its line. */
typedef struct vectra_curl_line vectra_curl_line;
vectra_curl_line *vectra_curl_line_open(void);
void vectra_curl_line_close(vectra_curl_line *line);
void vectra_curl_use_line(vectra_curl *x, vectra_curl_line *line);

/* `line` is a header as libcurl takes it. These return a CURLcode. */
int32_t vectra_curl_add_header(vectra_curl *x, const uint8_t *line, size_t len);
/* Logs in with a client certificate. Without a key, the certificate has it. libcurl copies all of it. */
int32_t vectra_curl_use_certificate(vectra_curl *x, const uint8_t *cert, size_t cert_len, const uint8_t *key, size_t key_len,
                                    const uint8_t *password, size_t password_len, int32_t is_pem);
/* Speaks HTTP/2 without asking the server first. */
int32_t vectra_curl_plain_http2(vectra_curl *x);
int32_t vectra_curl_start(vectra_curl *x);

/* Sends a body of `total` bytes that comes in pieces. Call it before `start`. When `wants` isn't -1, `step` can't go on until `give` has
 * brought a piece that starts at that place. A piece can be asked for again, because a request may have to be sent twice. */
int32_t vectra_curl_in_pieces(vectra_curl *x, uint64_t total);
int64_t vectra_curl_wants(vectra_curl *x);
int32_t vectra_curl_give(vectra_curl *x, uint64_t at, const uint8_t *data, size_t len);

/* For a response that is looked at while it arrives. Call `live` before `start`. It turns the time limit off, except for connecting. Until
 * `read_as` says whether the body is read in pieces, and after it says so, libcurl stops reading when about 1 MB waits. `began` is 1 when the
 * head has arrived. After copying the body, `taken` empties it. */
int32_t vectra_curl_live(vectra_curl *x);
int32_t vectra_curl_began(vectra_curl *x);
int32_t vectra_curl_read_as(vectra_curl *x, int32_t in_pieces);
int32_t vectra_curl_taken(vectra_curl *x);

/* Sends a body whose size isn't known: what `say` brings, until its `last`. Call it before `start`. */
int32_t vectra_curl_more_body(vectra_curl *x);
int32_t vectra_curl_say(vectra_curl *x, const uint8_t *data, size_t len, int32_t last);

/* Does what can be done without waiting. Returns -1 while it is running, then a CURLcode. */
int32_t vectra_curl_step(vectra_curl *x);
/* What to wait for before the next `step`, and for how long, at most `ms`. Fills `out` from its start with a socket * 4 + VECTRA_TO_READ
 * and VECTRA_TO_WRITE, and leaves the rest. Returns -1 when only `idle` can wait for it, which is libcurl's own way. */
enum { VECTRA_TO_READ = 1, VECTRA_TO_WRITE = 2 };
int32_t vectra_curl_waits_for(vectra_curl *x, int32_t ms, int64_t *out, size_t out_len);
/* How long this whole program used processors, in milliseconds. */
int64_t vectra_curl_used_ms(void);
/* Only waits. */
void vectra_curl_nap(int32_t ms);
void vectra_curl_idle(vectra_curl *x, int32_t ms);

void vectra_curl_result(vectra_curl *x, int64_t *out, size_t out_len);

/* Makes `step` end as soon as the connection, with its TLS, is open. Call it before `start`. Then `read` and `write` move bytes
 * without waiting. They return how many, 0 when they would have to wait, -1 when the server ended the connection, and -2 when it
 * was lost. `wait` waits up to `wait_ms` until what was asked for can go on. */
int32_t vectra_curl_connect_only(vectra_curl *x);
int64_t vectra_curl_read(vectra_curl *x, uint8_t *out, size_t out_len);
int64_t vectra_curl_write(vectra_curl *x, const uint8_t *data, size_t len);
/* The socket of the connection, or -1 when only `wait` can wait for it. */
int32_t vectra_curl_socket(vectra_curl *x);
int32_t vectra_curl_wait(vectra_curl *x, int32_t to_read, int32_t to_write, int32_t wait_ms);

/* `part` is 0 for the headers, 1 for the body, 2 for the error message and 3 for the full URL that a redirect points to. Of the
 * URL that was opened, 4 is the host and port, 5 the path and query, and 6 the `user:password`. 7 is
 * what libcurl says about its TLS library. */
uint64_t vectra_curl_len(vectra_curl *x, int32_t part);
void vectra_curl_copy(vectra_curl *x, int32_t part, uint8_t *out, size_t out_len);

#endif
