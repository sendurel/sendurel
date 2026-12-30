// compiler/machine/scripts/send-ctrl.c
// Starts a Windows program and sends it Ctrl+C, for
// check-interrupt.py:
//   send-ctrl.exe <program> <step>...
// A step is `=word` (wait for the word on the
// program's stderr), a number (that many
// milliseconds), `C` (Ctrl+C), `B` (Ctrl+Break) or
// `L` (a line on the program's input, which then
// ends). The input is a pipe that stays open else.
// The exit code is the program's, or 250 after 20 s.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <windows.h>

static char seen[1 << 16];
static volatile LONG size;
static HANDLE errRead;

static DWORD WINAPI errors(void *arg) {
  char b[4096];
  DWORD n, w;
  while (ReadFile(errRead, b, sizeof b, &n, 0) && n) {
    WriteFile(GetStdHandle(STD_ERROR_HANDLE), b, n, &w, 0);
    if (size + n < sizeof seen) {
      memcpy(seen + size, b, n);
      InterlockedExchangeAdd(&size, n);
    }
  }
  return 0;
}

static BOOL WINAPI ignore(DWORD kind) { return TRUE; }

int main(int argc, char **argv) {
  HANDLE out = GetStdHandle(STD_OUTPUT_HANDLE);
  HANDLE inRead, inWrite, errWrite;
  SECURITY_ATTRIBUTES sa = {sizeof sa, 0, TRUE};
  // a console of its own, so that nothing else gets
  // the events
  HANDLE err = GetStdHandle(STD_ERROR_HANDLE);
  FreeConsole();
  if (!AllocConsole()) fprintf(stderr, "no console\n");
  SetStdHandle(STD_OUTPUT_HANDLE, out);
  SetStdHandle(STD_ERROR_HANDLE, err);
  CreatePipe(&inRead, &inWrite, &sa, 0);
  CreatePipe(&errRead, &errWrite, &sa, 0);
  SetHandleInformation(inWrite, HANDLE_FLAG_INHERIT, 0);
  SetHandleInformation(errRead, HANDLE_FLAG_INHERIT, 0);
  SetHandleInformation(out, HANDLE_FLAG_INHERIT,
                       HANDLE_FLAG_INHERIT);
  STARTUPINFOA si = {sizeof si};
  si.dwFlags = STARTF_USESTDHANDLES;
  si.hStdInput = inRead;
  si.hStdOutput = out;
  si.hStdError = errWrite;
  PROCESS_INFORMATION pi;
  if (!CreateProcessA(argv[1], 0, 0, 0, TRUE, 0, 0, 0, &si,
                      &pi)) {
    fprintf(stderr, "not started: %lu\n", GetLastError());
    return 251;
  }
  CloseHandle(errWrite);
  CloseHandle(inRead);
  // set after the start: the program would inherit a
  // plain "ignore", but not a handler
  SetConsoleCtrlHandler(ignore, TRUE);
  HANDLE t = CreateThread(0, 0, errors, 0, 0, 0);
  for (int i = 2; i < argc; i++) {
    char *s = argv[i];
    if (*s == '=') {
      for (int k = 0; k < 2000 && !strstr(seen, s + 1); k++)
        Sleep(10);
    } else if (*s == 'C' || *s == 'B') {
      if (!GenerateConsoleCtrlEvent(
              *s == 'C' ? CTRL_C_EVENT : CTRL_BREAK_EVENT, 0))
        fprintf(stderr, "not sent: %lu\n", GetLastError());
    } else if (*s == 'L') {
      DWORD w;
      WriteFile(inWrite, "line\n", 5, &w, 0);
      CloseHandle(inWrite);
    } else
      Sleep(atoi(s));
  }
  DWORD code = 250;
  if (WaitForSingleObject(pi.hProcess, 20000))
    TerminateProcess(pi.hProcess, 250);
  WaitForSingleObject(pi.hProcess, 5000);
  GetExitCodeProcess(pi.hProcess, &code);
  WaitForSingleObject(t, 2000);
  return (int)code;
}
