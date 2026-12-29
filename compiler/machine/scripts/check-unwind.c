// Checks the unwind tables of a program for
// Windows with Windows' own walk of a stack.
//   check-unwind.exe [-n walks] program.exe [args]
// It holds the program at its first instruction
// until Windows has loaded it and its modules
// are read. Then it stops its first thread
// again and again, and walks the stack each
// time (StackWalk64, which reads .pdata). A walk
// must end at the start of the thread, in
// kernel32 or ntdll, or at the return address 0
// that starts the stack of a generator.
// A walk that ends elsewhere because the program
// is ending, so that its memory is already gone
// in part, says nothing of the tables: it is
// counted apart ("cut off").
// Only a walk with a frame of the program itself
// counts. A program that ends before the first
// of those is started again, up to RUNS times.
// Prints the counts, and the last addresses of
// up to ten walks that end elsewhere. Exit code
// 0 when there are walks and all end well, 1
// when one ends elsewhere, 2 when the tool
// cannot do its work, 3 when no walk met the
// program. Build:
//   x86_64-w64-mingw32-gcc -O2 -o check-unwind.exe
//     check-unwind.c -ldbghelp
// It is built for the processor of the programs
// it walks: for ARM64 with a compiler for that,
// or, where none has its libraries, by
// check-unwind-arm.sh, with no C library.
#define _WIN32_WINNT 0x0A00
#include <windows.h>
#include <dbghelp.h>
#ifdef NO_C_LIBRARY
// MinGW's own printf is in its C library
int printf(const char *, ...);
#else
#include <stdio.h>
#endif
#include <stdlib.h>
#include <string.h>

#define DEEP 20000
#define RUNS 200

// The registers of a thread by the names of one
// processor, and the instruction that holds a
// thread where it is: a jump to itself.
#if defined(__aarch64__) || defined(_M_ARM64)
#define PC Pc
#define FP Fp
#define SP Sp
#define MACHINE IMAGE_FILE_MACHINE_ARM64
#define HOLD 4
static const unsigned char self[HOLD] = {0x00, 0x00, 0x00, 0x14};
#else
#define PC Rip
#define FP Rbp
#define SP Rsp
#define MACHINE IMAGE_FILE_MACHINE_AMD64
#define HOLD 2
static const unsigned char self[HOLD] = {0xeb, 0xfe};
#endif

static PROCESS_INFORMATION pi;
static HANDLE nul;
static char cmd[8192];
static DWORD64 base;
static int walks, thread, gen, deep, bad, cut, signs;
static long long frames;

static int fail(const char *what) {
  printf("%s: error %lu\n", what, GetLastError());
  TerminateProcess(pi.hProcess, 1);
  return 0;
}

static int get(DWORD64 at, void *to, SIZE_T n) {
  return ReadProcessMemory(pi.hProcess, (void *)at, to, n, 0);
}

static int put(DWORD64 at, void *from, SIZE_T n) {
  return WriteProcessMemory(pi.hProcess, (void *)at, from, n, 0) &&
    FlushInstructionCache(pi.hProcess, (void *)at, n);
}

// Starts the program and leaves its first thread
// suspended at the entry point, with the modules
// loaded and known to dbghelp.
static int start(void) {
  // the program's own output is not wanted
  STARTUPINFOA si = {sizeof si};
  si.dwFlags = STARTF_USESTDHANDLES;
  si.hStdInput = si.hStdOutput = si.hStdError = nul;
  if (!CreateProcessA(0, cmd, 0, 0, TRUE, CREATE_SUSPENDED, 0, 0, &si, &pi)) {
    printf("cannot start: error %lu\n", GetLastError());
    return 0;
  }
  // PROCESS_BASIC_INFORMATION: the second word
  // is the PEB, which has the base at 16
  LONG (WINAPI *query)(HANDLE, int, void *, ULONG, ULONG *) = (void *)
    GetProcAddress(GetModuleHandleA("ntdll"), "NtQueryInformationProcess");
  DWORD64 info[6] = {0};
  DWORD pe, rva;
  if (query(pi.hProcess, 0, info, sizeof info, 0) < 0 ||
      !get(info[1] + 16, &base, 8) || !get(base + 0x3c, &pe, 4) ||
      !get(base + pe + 40, &rva, 4))
    return fail("the entry point");
  DWORD64 entry = base + rva;
  // a jump to itself holds the thread there
  unsigned char was[HOLD];
  if (!get(entry, was, HOLD) || !put(entry, (void *)self, HOLD))
    return fail("the hold");
  static CONTEXT c;
  ResumeThread(pi.hThread);
  for (int i = 0;; i++) {
    Sleep(1);
    if (WaitForSingleObject(pi.hProcess, 0) == WAIT_OBJECT_0 || i > 20000) {
      SetLastError(0);
      return fail("the program did not reach its entry point");
    }
    if (SuspendThread(pi.hThread) == (DWORD)-1) continue;
    memset(&c, 0, sizeof c);
    c.ContextFlags = CONTEXT_CONTROL;
    if (GetThreadContext(pi.hThread, &c) && c.PC == entry) break;
    ResumeThread(pi.hThread);
  }
  if (!SymInitialize(pi.hProcess, 0, TRUE)) return fail("SymInitialize");
  if (!put(entry, was, HOLD)) return fail("the end of the hold");
  return 1;
}

// Whether the program is ending: Windows takes
// its memory away while the walk reads it. The
// image and the place the thread stood on were
// there when it was stopped.
static int ending(const CONTEXT *at) {
  DWORD64 w;
  DWORD code = 0;
  int image = get(base, &w, 8), stack = get(at->SP, &w, 8);
  int active = GetExitCodeProcess(pi.hProcess, &code) && code == STILL_ACTIVE;
  printf("(image %s, stack %s, exit code %lx) ", image ? "there" : "gone",
    stack ? "there" : "gone", code);
  return !image || !stack || !active;
}

// One walk of the suspended thread. What is
// large is not on the stack: a build with no C
// library has nothing that grows the stack by
// more than a page.
static void walk(const CONTEXT *at) {
  DWORD64 last[6];
  int n, zero, own, strange;
  const char *mod;
  static IMAGEHLP_MODULE64 m;
  static CONTEXT c;
  static STACKFRAME64 f;
  m.SizeOfStruct = sizeof m;
  for (int again = 0;; again++) {
    c = *at;
    memset(&f, 0, sizeof f);
    f.AddrPC.Offset = c.PC;
    f.AddrFrame.Offset = c.FP;
    f.AddrStack.Offset = c.SP;
    f.AddrPC.Mode = f.AddrFrame.Mode = f.AddrStack.Mode = AddrModeFlat;
    memset(last, 0, sizeof last);
    n = zero = own = strange = 0;
    while (n < DEEP && StackWalk64(MACHINE, pi.hProcess,
        pi.hThread, &f, &c, 0, SymFunctionTableAccess64,
        SymGetModuleBase64, 0)) {
#ifdef _M_ARM64
      // dbghelp, walking another process, leaves
      // the signature on a return address that
      // was signed, also one of Windows' own
      // DLLs, and stops there. An address of a
      // program has 47 bits; the rest goes. So
      // this walk does not say whether the codes
      // name the signing: `unwind_self` does,
      // where Windows walks its own process.
      if (f.AddrPC.Offset >> 47) {
        f.AddrPC.Offset &= (1ull << 47) - 1;
        c.PC = f.AddrPC.Offset;
        f.AddrReturn.Offset &= (1ull << 47) - 1;
        signs++;
      }
#endif
      if (f.AddrPC.Offset == 0) { zero = 1; break; }
      DWORD64 b = SymGetModuleBase64(pi.hProcess, f.AddrPC.Offset);
      if (b == base) own = 1;
      if (b == 0) strange = 1;
      last[n % 6] = f.AddrPC.Offset;
      n++;
      if (f.AddrReturn.Offset == 0) zero = 1;
    }
    // a DLL that was loaded since the start
    if (!strange || again) break;
    SymRefreshModuleList(pi.hProcess);
  }
  DWORD64 end = n ? last[(n - 1) % 6] : 0;
  mod = end && SymGetModuleInfo64(pi.hProcess, end, &m) ? m.ModuleName : "?";
  int top = !_stricmp(mod, "ntdll") || !_stricmp(mod, "kernel32");
  int fine = top || n == DEEP || (zero && strcmp(mod, "?"));
  int over = !fine && ending(at);
  if (over) cut++;
  if (own && !over) {
    walks++;
    frames += n;
    if (top) thread++;
    else if (n == DEEP) deep++;
    else if (fine) gen++;
  }
  if (!fine && (over || bad++ < 10)) {
    printf("a walk of %d frames %s in %s, last first:", n,
      over ? "is cut off" : "ends", mod);
    for (int i = 1; i <= 6 && i <= n; i++) {
      DWORD64 p = last[(n - i) % 6];
      printf(" %llx", p - SymGetModuleBase64(pi.hProcess, p));
    }
    printf("\n");
  }
}

int main(int argc, char **argv) {
  int want = 2000, a = 1, runs = 0;
  if (argc > 3 && !strcmp(argv[1], "-n")) {
    want = atoi(argv[2]);
    a = 3;
  }
  if (a >= argc) return 2;
  for (int i = a; i < argc; i++) {
    strcat(cmd, i > a ? " \"" : "\"");
    strcat(cmd, argv[i]);
    strcat(cmd, "\"");
  }
  SECURITY_ATTRIBUTES sa = {sizeof sa, 0, TRUE};
  nul = CreateFileA("NUL", GENERIC_READ | GENERIC_WRITE,
    FILE_SHARE_READ | FILE_SHARE_WRITE, &sa, OPEN_EXISTING, 0, 0);
  unsigned r = 1;
  while (walks == 0 && bad == 0 && runs < RUNS) {
    runs++;
    if (!start()) return 2;
    ResumeThread(pi.hThread);
    while (walks < want) {
      // a pause of a length that varies
      r = r * 1103515245 + 12345;
      for (volatile int i = (r >> 16) % 40000; i > 0; i--);
      if (WaitForSingleObject(pi.hProcess, 0) == WAIT_OBJECT_0) break;
      if (SuspendThread(pi.hThread) == (DWORD)-1) break;
      static CONTEXT c;
      memset(&c, 0, sizeof c);
      c.ContextFlags = CONTEXT_FULL;
      if (GetThreadContext(pi.hThread, &c)) walk(&c);
      ResumeThread(pi.hThread);
    }
    TerminateProcess(pi.hProcess, 0);
    WaitForSingleObject(pi.hProcess, 1000);
    SymCleanup(pi.hProcess);
    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
  }
  printf("%d walks, %lld frames: %d end at the start of the thread, "
    "%d at the start of a generator, %d past %d frames, %d elsewhere, "
    "%d cut off", walks, frames, thread, gen, deep, DEEP, bad, cut);
  if (signs) printf(", %d signatures taken off", signs);
  if (runs > 1) printf(" (%d runs)", runs);
  printf("\n");
  return bad > 0 ? 1 : walks == 0 ? 3 : 0;
}

#ifdef NO_C_LIBRARY
// The start of the program where no C library
// is linked: the arguments come from msvcrt.dll.
int __getmainargs(int *, char ***, char ***, int, int *);
void mainCRTStartup(void) {
  int argc = 0, info = 0;
  char **argv = 0, **env = 0;
  __getmainargs(&argc, &argv, &env, 0, &info);
  ExitProcess(main(argc, argv));
}
#endif
