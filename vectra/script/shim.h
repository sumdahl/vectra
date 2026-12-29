/* Runs one script in its own engine. Everything a script can do is in api.js. */
#include <stddef.h>
#include <stdint.h>

typedef struct vectra_run vectra_run;

/* Returns NULL only when there is no memory. */
vectra_run *vectra_script_open(void);
/* Runs the script and waits for it. Call it once. */
void vectra_script_run(vectra_run *run, const uint8_t *code, size_t code_len, const uint8_t *input, size_t input_len,
                       int64_t timeout_ms, uint64_t max_memory);
/* Stops the script. This is the only function that another thread may call while the script runs. */
void vectra_script_stop(vectra_run *run);
/* 0: the output is complete. 1: the script was stopped, and the output has what it did before. 2: there is no output. */
int32_t vectra_script_status(const vectra_run *run);
uint64_t vectra_script_len(const vectra_run *run);
void vectra_script_copy(const vectra_run *run, uint8_t *out, size_t out_len);
void vectra_script_close(vectra_run *run);
