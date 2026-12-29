// Runs a program of Linux x64 under a shadow stack made in
// software, for a machine that has none. It stops where a
// processor would stop the program, and says where: exit
// code 99, with the return addresses of the stack and of
// the shadow stack.
//
//   S=compiler/machine/scripts
//   gcc -O2 -o out/shadow-run $S/shadow-run.c
//   RUNNER=out/shadow-run $S/check-native.sh handlers
//
// It does about 200,000 calls and returns in a second. A
// case that makes many millions, such as `deep`, `segments`
// or `become`, passes the time limit of check-native.sh,
// exit code 124. That says nothing of the shadow stack: a
// fault is always 99. LIMIT=300 gives each case 300 seconds.
//
// The program must be static, on musl, as the tools build
// it. Each call, return, system call and instruction of the
// shadow stack is replaced with a breakpoint (`int3`), and
// done here through ptrace. It answers the two system calls
// that make a shadow stack, so the program believes that the
// kernel has them. A shadow stack is plain memory here: what
// is tested is that it stays right, not that no one can
// write it. Each thread has its own. A child process runs
// without. SHADOW_COUNTS=1 prints what was done at the end.
#define _GNU_SOURCE
#include <fcntl.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/personality.h>
#include <sys/ptrace.h>
#include <sys/user.h>
#include <sys/wait.h>
#include <unistd.h>
typedef uint64_t u64;
typedef unsigned char u8;

typedef struct {
  pid_t id;
  int seen;    // its first stop is over
  int on;      // it has a shadow stack
  int wants;   // a new thread that gets one at its first stop
  int inCall;  // the kernel runs a system call for it
  u64 back;    // where it goes on after that
  u64 ssp;
  int handling; // its next stop is the start of a handler
  int depth;    // the handlers that are open, and for each
  struct { int inCall; u64 back; } kept[8];  // what it left
} Thread;

static Thread threads[4096], *now;
static int nthreads;
static pid_t child;
static int mem;                  // /proc/<pid>/mem
static struct user_regs_struct r;  // of `now`
static u64 base, textAt, textEnd, gate;
static u8 *orig, *patched;
static struct { u64 from, to; } maps[1 << 20];
static int nmaps;
static u64 stops, switches;
static const u64 firstSize = 8 << 20;

static int get(u64 at, void *to, int n) { return pread(mem, to, n, at) == n; }
static int put(u64 at, const void *p, int n) { return pwrite(mem, p, n, at) == n; }

static int onShadow(u64 at) {
  for (int i = nmaps - 1; i >= 0; i--)
    if (at >= maps[i].from && at + 8 <= maps[i].to) return 1;
  return 0;
}

static void fault(const char *what) {
  fprintf(stderr, "shadow stack: %s, at %llx (the program is at %llx)\n",
          what, (long long)(r.rip - base), (long long)base);
  u64 frame[2], v, fp = r.rbp;
  fprintf(stderr, "the stack returns to:");
  for (int i = 0; i < 30 && get(fp, frame, 16) && frame[1]; i++) {
    fprintf(stderr, " %llx", (long long)(frame[1] - base));
    fp = frame[0];
  }
  fprintf(stderr, "\nthe shadow stack:");
  for (int i = 0; i < 30; i++) {
    if (!onShadow(now->ssp + 8 * i) || !get(now->ssp + 8 * i, &v, 8)) break;
    fprintf(stderr, " %llx", (long long)(v - base));
  }
  fprintf(stderr, "\n");
  kill(child, SIGKILL);
  exit(99);
}

static u64 load(u64 at, const char *what) {
  u64 v;
  if (!onShadow(at) || !get(at, &v, 8)) fault(what);
  return v;
}

static void store(u64 at, u64 v, const char *what) {
  if (!onShadow(at) || !put(at, &v, 8)) fault(what);
}

// Register `n` as an instruction numbers them.
static u64 *reg(int n) {
  unsigned long long *t[] = {&r.rax, &r.rcx, &r.rdx, &r.rbx, &r.rsp, &r.rbp,
    &r.rsi, &r.rdi, &r.r8, &r.r9, &r.r10, &r.r11, &r.r12, &r.r13, &r.r14, &r.r15};
  return (u64 *)t[n];
}

static Thread *threadOf(pid_t id) {
  for (int i = 0; i < nthreads; i++)
    if (threads[i].id == id) return &threads[i];
  if (nthreads == 4096) { fprintf(stderr, "too many threads\n"); exit(96); }
  threads[nthreads].id = id;
  return &threads[nthreads++];
}

static void goOn(int sig) { ptrace(PTRACE_CONT, now->id, 0, sig); }

// Maps memory in the program, by the `syscall` at `gate`.
static u64 shadowNew(u64 size, int token) {
  struct user_regs_struct s = r;
  int st;
  s.rip = gate; s.rax = 9; s.rdi = 0; s.rsi = size; s.rdx = 3;
  s.r10 = 0x22; s.r8 = -1; s.r9 = 0; s.orig_rax = -1;
  ptrace(PTRACE_SETREGS, now->id, 0, &s);
  ptrace(PTRACE_CONT, now->id, 0, 0);
  waitpid(now->id, &st, __WALL);
  ptrace(PTRACE_GETREGS, now->id, 0, &s);
  if (!WIFSTOPPED(st) || s.rip != gate + 3) {
    fprintf(stderr, "a map for the shadow stack did not end\n"); exit(96);
  }
  if (s.rax > -4096ull) return 0;
  maps[nmaps].from = s.rax;
  maps[nmaps++].to = s.rax + size;
  if (token) {
    u64 v = (s.rax + size) | 1;
    put(s.rax + size - 8, &v, 8);
  }
  return s.rax;
}

static void firstShadow(void) {
  now->on = 1;
  now->ssp = shadowNew(firstSize, 0) + firstSize;
}

static int i32(const u8 *k) { int d; memcpy(&d, k, 4); return d; }

// The address of the operand at `k` (its ModRM byte), which
// stands at `at` in the program; its length in `len`.
static u64 operand(const u8 *k, int rex, u64 at, int *len) {
  int mod = k[0] >> 6, rm = k[0] & 7, n = 1, ripOnly = 0;
  u64 a = 0;
  if (rm == 4) {
    int sib = k[n++], b = sib & 7, x = ((sib >> 3) & 7) | ((rex & 2) << 2);
    if (x != 4) a += *reg(x) << (sib >> 6);
    if (b == 5 && mod == 0) { a += i32(k + n); n += 4; }
    else a += *reg(b | ((rex & 1) << 3));
  } else if (rm == 5 && mod == 0) ripOnly = 1;
  else a += *reg(rm | ((rex & 1) << 3));
  if (mod == 1) a += (signed char)k[n++];
  else if (mod == 2 || ripOnly) { a += i32(k + n); n += 4; }
  *len = n;
  return ripOnly ? a + at + n : a;
}

static void call(u64 to, u64 back) {
  r.rsp -= 8;
  if (!put(r.rsp, &back, 8)) fault("the stack has no page for a call");
  if (now->on) {
    store(now->ssp - 8, back, "it has no page for a call");
    now->ssp -= 8;
  }
  r.rip = to;
}

static void ret(int more) {
  u64 to;
  if (!get(r.rsp, &to, 8)) fault("the stack has no page for a return");
  if (now->on) {
    if (load(now->ssp, "it has no page for a return") != to)
      fault("a return goes elsewhere");
    now->ssp += 8;
  }
  r.rsp += 8 + more;
  r.rip = to;
}

// A system call that ends at `next`.
static void systemCall(u64 next) {
  if (r.rax == 158 && r.rdi == 0x5001) {         // ARCH_SHSTK_ENABLE
    firstShadow();
    r.rax = 0;
  } else if (r.rax == 158 && r.rdi == 0x5002) {  // ARCH_SHSTK_DISABLE
    now->on = 0;
    r.rax = 0;
  } else if (r.rax == 453) {                     // map_shadow_stack
    u64 at = shadowNew((r.rsi + 4095) & ~4095ull, r.rdx & 1);
    r.rax = at ? at : -12;
  } else if (r.rax == 15) {                      // rt_sigreturn
    if (now->on) {
      u64 to = load(now->ssp, "it has no page for a handler's end");
      if (!(to >> 63)) fault("a handler ends, and none was open");
      now->ssp = to & ~(1ull << 63);
    }
    if (now->depth == 0) fault("a handler ends, and none was open");
    now->depth--;
    now->inCall = now->kept[now->depth].inCall;
    now->back = now->kept[now->depth].back;
    r.rip = gate;
    return;
  } else {
    if (r.rax == 11)                             // munmap
      for (int i = 0; i < nmaps; i++) {
        if (maps[i].from != r.rdi) continue;
        for (int t = 0; t < nthreads; t++)
          if (threads[t].on && threads[t].ssp > maps[i].from &&
              threads[t].ssp <= maps[i].to)
            fault("the one in force is unmapped");
        maps[i] = maps[--nmaps];
        break;
      }
    now->inCall = 1;
    now->back = next;
    r.rip = gate;
    return;
  }
  r.rip = next;
}

// Whether the program has a handler for the signal.
static int handles(int sig) {
  char line[256];
  unsigned long long set = 0;
  snprintf(line, sizeof line, "/proc/%d/status", now->id);
  FILE *f = fopen(line, "r");
  while (f && fgets(line, sizeof line, f)) sscanf(line, "SigCgt: %llx", &set);
  if (f) fclose(f);
  return set >> (sig - 1) & 1;
}

// Gives the signal to the program. One step ends at the
// first instruction of the handler.
static void signalled(int sig) {
  if (!handles(sig)) { goOn(sig); return; }
  now->handling = 1;
  ptrace(PTRACE_SINGLESTEP, now->id, 0, sig);
}

// A handler starts: the kernel has put its return address on
// the stack, and puts it on the shadow stack too, above the
// place where that was. What the signal broke off waits.
static void handlerStarts(void) {
  u64 back;
  now->handling = 0;
  if (now->depth == 8) fault("too many handlers are open");
  now->kept[now->depth].inCall = now->inCall;
  now->kept[now->depth++].back = now->back;
  now->inCall = 0;
  if (now->on) {
    if (!get(r.rsp, &back, 8)) fault("the stack has no page for a handler");
    store(now->ssp - 8, now->ssp | 1ull << 63, "it has no page for a handler");
    store(now->ssp - 16, back, "it has no page for a handler");
    now->ssp -= 16;
  }
  goOn(0);
}

// Does the instruction at the breakpoint that `now` is at.
static void step(void) {
  u64 at = r.rip - 1;
  if (at < textAt || at >= textEnd || patched[at - textAt] != 0xcc ||
      orig[at - textAt] == 0xcc)
    fault("a breakpoint of the program's own");
  if (stops++ == 0) {
    u8 own[3] = {0x0f, 0x05, 0xcc};
    if (at < gate + 3 || !put(gate, own, 3)) {
      fprintf(stderr, "no place for a system call\n"); exit(96);
    }
  }
  r.rip = at;
  if (now->wants) { now->wants = 0; firstShadow(); }
  const u8 *k = orig + (at - textAt);
  int rex = 0, n;
  u64 next = at;
  while (*k == 0xf3 || *k == 0xf2 || *k == 0x66 || *k == 0x3e || *k == 0x2e)
    k++, next++;
  if ((*k & 0xf0) == 0x40) rex = *k++, next++;
  int rm = k[2] & 7 | ((rex & 1) << 3);
  if (k[0] == 0xe8) call(next + 5 + i32(k + 1), next + 5);
  else if (k[0] == 0xff) {
    u64 to;
    if (k[1] >= 0xc0) { to = *reg(k[1] & 7 | ((rex & 1) << 3)); n = 1; }
    else if (!get(operand(k + 1, rex, next + 1, &n), &to, 8))
      fault("a call through memory with no page");
    call(to, next + 1 + n);
  } else if (k[0] == 0xc3) ret(0);
  else if (k[0] == 0xc2) ret(k[1] | (k[2] << 8));
  else if (k[0] == 0x0f && k[1] == 0x05) systemCall(next + 2);
  else if (k[0] == 0x0f && k[1] == 0x1e) {       // rdsspq
    if (now->on) *reg(rm) = now->ssp;
    r.rip = next + 3;
  } else if (!now->on) fault("an instruction for it, and there is none");
  else if (k[1] == 0xae) {                       // incsspq
    int by = *reg(rm) & 255;
    // it reads the first and the last word
    load(now->ssp, "`incsspq` reads past its end");
    if (by) load(now->ssp + 8 * (by - 1), "`incsspq` reads past its end");
    now->ssp += 8 * by;
    r.rip = next + 3;
  } else if (k[2] == 0xea) {                     // saveprevssp
    u64 old = load(now->ssp, "`saveprevssp` finds no page");
    if (!(old & 2)) fault("`saveprevssp` finds no token");
    old &= ~3ull;
    store(old - 8, old | 1, "`saveprevssp` has no page for the token");
    now->ssp += 8;
    r.rip = next + 3;
  } else {                                       // rstorssp
    u64 to = operand(k + 2, rex, next + 2, &n);
    if (load(to, "`rstorssp` finds no page") != ((to + 8) | 1))
      fault("`rstorssp` finds no token");
    store(to, now->ssp | 3, "`rstorssp` finds no page");
    now->ssp = to;
    switches++;
    r.rip = next + 2 + n;
  }
  ptrace(PTRACE_SETREGS, now->id, 0, &r);
  goOn(0);
}

// Starts the program with a breakpoint at each place.
static void begin(char **args) {
  char line[1024];
  unsigned long long at, va = 0, size = 0, from;
  int st;
  snprintf(line, sizeof line, "readelf -lW '%s'", args[0]);
  FILE *f = popen(line, "r");
  while (fgets(line, sizeof line, f))
    if (strstr(line, " LOAD ") && strstr(line, " R E "))
      sscanf(line, " LOAD %*s %llx %*s %*s %llx", &va, &size);
  pclose(f);
  if (size == 0) { fprintf(stderr, "%s has no code\n", args[0]); exit(96); }
  child = fork();
  if (child == 0) {
    personality(ADDR_NO_RANDOMIZE);
    ptrace(PTRACE_TRACEME, 0, 0, 0);
    execv(args[0], args);
    _exit(127);
  }
  waitpid(child, &st, 0);
  if (!WIFSTOPPED(st)) { fprintf(stderr, "%s does not start\n", args[0]); exit(96); }
  ptrace(PTRACE_SETOPTIONS, child, 0, PTRACE_O_TRACECLONE | PTRACE_O_TRACEFORK |
         PTRACE_O_TRACEVFORK | PTRACE_O_EXITKILL);
  snprintf(line, sizeof line, "/proc/%d/mem", child);
  mem = open(line, O_RDWR);
  snprintf(line, sizeof line, "/proc/%d/maps", child);
  f = fopen(line, "r");
  while (fgets(line, sizeof line, f))
    if (strstr(line, "r-xp") && strchr(line, '/')) {
      sscanf(line, "%llx", &from);
      base = from - (va & ~4095ull);
      break;
    }
  fclose(f);
  textAt = base + va;
  textEnd = textAt + size;
  orig = calloc(1, size + 16);
  patched = malloc(size + 16);
  get(textAt, orig, size);
  memcpy(patched, orig, size + 16);
  snprintf(line, sizeof line, "objdump -d --no-show-raw-insn '%s'", args[0]);
  f = popen(line, "r");
  while (fgets(line, sizeof line, f)) {
    char a[64] = "", b[64] = "";
    if (sscanf(line, " %llx: %63s %63s", &at, a, b) < 2) continue;
    const char *what = strcmp(a, "notrack") && strcmp(a, "bnd") &&
      strcmp(a, "repz") ? a : b;
    if (strncmp(what, "call", 4) && strncmp(what, "ret", 3) &&
        strncmp(what, "rdssp", 5) && strncmp(what, "incssp", 6) &&
        strncmp(what, "syscall", 7) && strncmp(what, "rstorssp", 8) &&
        strncmp(what, "saveprevssp", 11)) continue;
    if (at >= va && at < va + size) patched[at - va] = 0xcc;
  }
  pclose(f);
  put(textAt, patched, size);
  // a `syscall` of our own over the first instructions, which
  // run once: step() writes it at the first breakpoint
  // the kernel's own code for the clock has returns that are
  // not seen here: the program is told that there is none
  u64 p, v;
  ptrace(PTRACE_GETREGS, child, 0, &r);
  gate = r.rip;
  get(r.rsp, &v, 8);
  p = r.rsp + 8 * (v + 2);
  do { get(p, &v, 8); p += 8; } while (v);
  for (; get(p, &v, 8) && v; p += 16)
    if (v == 33) { v = 1; put(p, &v, 8); }
  now = threadOf(child);
  now->seen = 1;
  goOn(0);
}

// A child process is let go, with the code as it was.
static void letGo(pid_t id) {
  char name[64];
  int st;
  // its first stop may have come before the event of its maker
  Thread *made = threadOf(id);
  if (!made->seen) waitpid(id, &st, __WALL);
  memset(made, 0, sizeof *made);
  snprintf(name, sizeof name, "/proc/%d/mem", id);
  int f = open(name, O_RDWR);
  if (pwrite(f, orig, textEnd - textAt, textAt) < 0) perror(name);
  close(f);
  // it is at the end of the call that made it
  struct user_regs_struct s;
  ptrace(PTRACE_GETREGS, id, 0, &s);
  s.rip = now->back;
  ptrace(PTRACE_SETREGS, id, 0, &s);
  ptrace(PTRACE_DETACH, id, 0, 0);
}

int main(int n, char **args) {
  int st;
  unsigned long id;
  if (n < 2) { fprintf(stderr, "usage: shadow-run program [arguments]\n"); return 96; }
  begin(args + 1);
  for (;;) {
    pid_t t = waitpid(-1, &st, __WALL);
    if (t < 0) return 96;
    now = threadOf(t);
    if (WIFEXITED(st) || WIFSIGNALED(st)) {
      now->on = 0;
      now->id = 0;
      if (t != child) continue;
      if (getenv("SHADOW_COUNTS"))
        fprintf(stderr, "stops %llu, switches %llu, threads %d\n",
                (long long)stops, (long long)switches, nthreads);
      return WIFEXITED(st) ? WEXITSTATUS(st) : 128 + WTERMSIG(st);
    }
    int sig = WSTOPSIG(st), event = st >> 16;
    if (event == PTRACE_EVENT_CLONE) {
      ptrace(PTRACE_GETEVENTMSG, t, 0, &id);
      Thread *made = threadOf(id);
      made->wants = now->on;
      made->inCall = 1;
      made->back = now->back;
      goOn(0);
      // its first stop may have come before this event
      if (!made->seen) waitpid(id, &st, __WALL);
      made->seen = 1;
      now = made;
      goOn(0);
    } else if (event == PTRACE_EVENT_FORK || event == PTRACE_EVENT_VFORK) {
      ptrace(PTRACE_GETEVENTMSG, t, 0, &id);
      letGo(id);
      goOn(0);
    } else if (sig == SIGSTOP && !now->seen) {
      // a new thread waits for the event of its maker
      now->seen = 1;
    } else if (sig == SIGTRAP) {
      ptrace(PTRACE_GETREGS, t, 0, &r);
      if (now->handling) handlerStarts();
      else if (now->inCall) {
        now->inCall = 0;
        r.rip = r.rcx = now->back;
        ptrace(PTRACE_SETREGS, t, 0, &r);
        goOn(0);
      } else step();
    } else if (sig == SIGSEGV || sig == SIGBUS || sig == SIGILL || sig == SIGFPE) {
      ptrace(PTRACE_GETREGS, t, 0, &r);
      if (!handles(sig)) fault(strsignal(sig));
      signalled(sig);
    } else signalled(sig);
  }
}
