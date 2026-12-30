/* compiler/machine/scripts/sign-probe-win.c
   sign-probe-win.exe <what> <program>
   What sign-probe.c does, for a program for
   Windows on ARM64, from outside: it starts the
   program with a pipe as its input, waits until
   it reads, stops its thread, goes up the frames
   by x29, and changes the first return address
   of the program's own code. <what> is look,
   strip or swap. Then it ends the input, and
   says how the program ended.
   Built with no C library and no headers:
     clang -target aarch64-pc-windows-msvc
       -O1 -ffreestanding -c sign-probe-win.c
     lld-link /entry:start /subsystem:console
       /nodefaultlib sign-probe-win.obj k.lib
   with k.lib from sign-probe-win.def by
   llvm-dlltool. */
typedef unsigned long long u64;
typedef unsigned int u32;
typedef void *H;
#define API __declspec(dllimport)
API H GetStdHandle(u32);
API int WriteFile(H, const void *, u32, u32 *, void *);
API void ExitProcess(u32);
API char *GetCommandLineA(void);
API int CreatePipe(H *, H *, void *, u32);
API int SetHandleInformation(H, u32, u32);
API int CreateProcessA(const char *, char *, void *, void *, int, u32,
    void *, const char *, void *, void *);
API u32 SuspendThread(H);
API u32 ResumeThread(H);
API int GetThreadContext(H, void *);
API int ReadProcessMemory(H, u64, void *, u64, u64 *);
API int WriteProcessMemory(H, u64, const void *, u64, u64 *);
API int CloseHandle(H);
API u32 WaitForSingleObject(H, u32);
API int GetExitCodeProcess(H, u32 *);
API int TerminateProcess(H, u32);
API void Sleep(u32);
API H GetModuleHandleA(const char *);
API void *GetProcAddress(H, const char *);

/* an address of a program has 47 bits */
#define PLAIN(v) ((v) & 0x7fffffffffffULL)

static void put(const char *s)
{
    u32 n = 0, w;
    while (s[n])
        n++;
    WriteFile(GetStdHandle((u32)-11), s, n, &w, 0);
}

static void num(u64 v, u32 base)
{
    char b[24];
    int i = 23;
    b[i] = 0;
    do {
        b[--i] = "0123456789abcdef"[v % base];
        v /= base;
    } while (v);
    put(b + i);
}

static void die(const char *s)
{
    put(s);
    put("\n");
    ExitProcess(3);
}

/* STARTUPINFOA, PROCESS_INFORMATION and CONTEXT
   of ARM64, as words */
static __declspec(align(16)) u64 si[13], ctx[114];
static struct { H proc, thread; u32 pid, tid; } pi;

static u64 peek(u64 at)
{
    u64 v = 0;
    ReadProcessMemory(pi.proc, at, &v, 8, 0);
    return v;
}

void start(void)
{
    char *c = GetCommandLineA(), what;
    H rd, wr;
    u64 info[6], base, size, fp, at[64], v[64];
    u32 code = 0, sa[6] = {24, 0, 0, 0, 1, 0};
    int n = 0, with = 0, i;
    long (*query)(H, int, void *, u32, u32 *);

    while (*c && *c != ' ')
        c++;
    while (*c == ' ')
        c++;
    what = c[0] == 's' ? c[1] : c[0];
    while (*c && *c != ' ')
        c++;
    while (*c == ' ')
        c++;
    if (!CreatePipe(&rd, &wr, sa, 0))
        die("no pipe");
    SetHandleInformation(wr, 1, 0);
    *(u32 *)si = 104;
    *(u32 *)((char *)si + 60) = 0x100;
    si[10] = (u64)rd;
    si[11] = (u64)GetStdHandle((u32)-11);
    si[12] = (u64)GetStdHandle((u32)-12);
    if (!CreateProcessA(0, c, 0, 0, 1, 0, 0, 0, si, &pi))
        die("the program does not start");
    CloseHandle(rd);
    Sleep(1500);
    if (SuspendThread(pi.thread) == (u32)-1)
        die("the thread does not stop");
    *(u32 *)ctx = 0x400003;
    if (!GetThreadContext(pi.thread, ctx))
        die("no context");
    query = (void *)GetProcAddress(GetModuleHandleA("ntdll"),
        "NtQueryInformationProcess");
    query(pi.proc, 0, info, sizeof info, 0);
    base = peek(info[1] + 16);
    size = peek(base + (u32)peek(base + 60) + 80) & 0xffffffff;
    /* x29 is the word at 8 + 8 * 29 */
    for (fp = ctx[30], i = 0; fp && i < 1000 && n < 64; i++) {
        u64 r = peek(fp + 8), up = peek(fp);
        if (PLAIN(r) >= base && PLAIN(r) < base + size) {
            at[n] = fp + 8;
            v[n++] = r;
            with += r != PLAIN(r);
        }
        if (up <= fp)
            break;
        fp = up;
    }
    put("frames ");
    num(n, 10);
    put(", signed ");
    num(with, 10);
    put("\n");
    if (n < 2) {
        TerminateProcess(pi.proc, 3);
        die("no frames of the program");
    }
    if (what == 't')
        v[0] = PLAIN(v[0]);
    if (what == 'w') {
        for (i = 1; i < n && PLAIN(v[i]) == PLAIN(v[0]); i++)
            ;
        if (i == n)
            die("no other frame");
        v[0] = v[i];
    }
    if (what != 'l')
        WriteProcessMemory(pi.proc, at[0], v, 8, 0);
    ResumeThread(pi.thread);
    CloseHandle(wr);
    if (WaitForSingleObject(pi.proc, 20000) != 0)
        TerminateProcess(pi.proc, 4);
    GetExitCodeProcess(pi.proc, &code);
    put("exit ");
    num(code, 16);
    put("\n");
    ExitProcess(0);
}
