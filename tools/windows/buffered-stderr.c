/* Batch MinGW stderr writes to the redirected test log. No changes to game
 * clocks or guest threads. Explicit fflush (including window close) still works. */
#include <windows.h>
#include <process.h>
#include <stdio.h>
#include <stdlib.h>
#include <io.h>

static char log_buffer[32768];
static HANDLE stop_event, worker;

static unsigned __stdcall drain_log(void *unused)
{
    (void)unused;
    while (WaitForSingleObject(stop_event, 100) == WAIT_TIMEOUT)
        fflush(stderr);
    return 0;
}

static void stop_log(void)
{
    SetEvent(stop_event);
    WaitForSingleObject(worker, INFINITE);
    CloseHandle(worker);
    CloseHandle(stop_event);
    fflush(stderr);
}

__attribute__((constructor))
static void start_log(void)
{
    if (_isatty(_fileno(stderr)) || getenv("FABLE_UNBUFFERED_LOG"))
        return;
    stop_event = CreateEventW(NULL, TRUE, FALSE, NULL);
    if (!stop_event)
        return;
    if (setvbuf(stderr, log_buffer, _IOFBF, sizeof log_buffer) != 0) {
        CloseHandle(stop_event);
        return;
    }
    worker = (HANDLE)_beginthreadex(NULL, 0, drain_log, NULL, 0, NULL);
    if (!worker) {
        setvbuf(stderr, NULL, _IONBF, 0);
        CloseHandle(stop_event);
        return;
    }
    if (atexit(stop_log) != 0) {
        stop_log();
        setvbuf(stderr, NULL, _IONBF, 0);
    }
}
