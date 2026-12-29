// compiler/machine/scripts/start-env.c
// Starts a Windows program with some variables of
// the environment set to the empty text, for
// check-windows.sh:
//   start-env.exe <name>... -- <program> <arg>...
// WSL does not hand over a variable that is empty,
// though Windows keeps one and gives it to a child.
// The exit code is the program's, or 250 when it
// does not start.
//   x86_64-w64-mingw32-gcc -O2 -municode
//     -o start-env.exe start-env.c
#include <stdio.h>
#include <wchar.h>
#include <windows.h>

int wmain(int argc, wchar_t **argv) {
  int i = 1;
  for (; i < argc && wcscmp(argv[i], L"--"); i++)
    SetEnvironmentVariableW(argv[i], L"");
  // the program's part of the command line, with
  // its quotes as they were given
  wchar_t *line = wcsstr(GetCommandLineW(), L" -- ");
  if (i >= argc || !line) return 250;
  STARTUPINFOW si = {sizeof si};
  PROCESS_INFORMATION pi;
  if (!CreateProcessW(0, line + 4, 0, 0, TRUE, 0, 0, 0, &si, &pi)) {
    fprintf(stderr, "not started: %lu\n", GetLastError());
    return 250;
  }
  WaitForSingleObject(pi.hProcess, INFINITE);
  DWORD code = 250;
  GetExitCodeProcess(pi.hProcess, &code);
  return code;
}
