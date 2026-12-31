/* Runs one script in a process of its own. Everything a script can do is in api.js. */
#include <stdbool.h>

/* A program that has this file and is started with only this argument runs one script instead of its `main`. */
#define VECTRA_SCRIPT_ARGUMENT "--vectra-script-process"

/* Whether this program can start itself that way. */
bool vectra_script_ready(void);
