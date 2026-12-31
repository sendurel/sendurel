// compiler/machine/scripts/macho-run.c
// Runs a program for macOS on arm64 on a Linux
// of arm64 (or under qemu), to try what the
// compiler writes where there is no Mac. It
// maps the segments, applies the chained fixups,
// and binds each name of libSystem to a function
// here or in the C library of Linux. What macOS
// has in another shape is translated: `struct
// stat`, `struct dirent`, the flags of `open` and
// `mmap`, the clocks, and the arguments past the
// named ones, which macOS passes on the stack.
// It is no proof that a program runs on a Mac.
//
//   aarch64-linux-gnu-gcc -static -O1
//     -o macho-run macho-run.c -lm
//   qemu-aarch64 macho-run <program> [args]
#define _GNU_SOURCE
#include <arpa/inet.h>
#include <ctype.h>
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <malloc.h>
#include <math.h>
#include <poll.h>
#include <pthread.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/random.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define PUT(p, at, t, v) (*(t *)((char *)(p) + (at)) = (t)(v))

static void to_mac(const struct stat *s, void *m) {
  memset(m, 0, 144);
  PUT(m, 0, int32_t, s->st_dev);
  PUT(m, 4, uint16_t, s->st_mode);
  PUT(m, 6, uint16_t, s->st_nlink);
  PUT(m, 8, uint64_t, s->st_ino);
  PUT(m, 48, int64_t, s->st_mtim.tv_sec);
  PUT(m, 56, int64_t, s->st_mtim.tv_nsec);
  PUT(m, 96, int64_t, s->st_size);
}
static int m_stat(const char *p, void *m) {
  struct stat s;
  int r = stat(p, &s);
  if (r == 0) to_mac(&s, m);
  return r;
}
static int m_lstat(const char *p, void *m) {
  struct stat s;
  int r = lstat(p, &s);
  if (r == 0) to_mac(&s, m);
  return r;
}
static int m_fstat(int fd, void *m) {
  struct stat s;
  int r = fstat(fd, &s);
  if (r == 0) to_mac(&s, m);
  return r;
}
static void *m_readdir(void *d) {
  static char e[1100];
  struct dirent *x = readdir(d);
  if (!x) return 0;
  memset(e, 0, 21);
  PUT(e, 18, uint16_t, strlen(x->d_name));
  PUT(e, 20, uint8_t, x->d_type);
  strcpy(e + 21, x->d_name);
  return e;
}
int c_open(const char *p, int f, int mode) {
  int l = f & 3;
  if (f & 0x200) l |= O_CREAT;
  if (f & 0x400) l |= O_TRUNC;
  if (f & 8) l |= O_APPEND;
  if (f & ~0x60b) { fprintf(stderr, "macho-run: open %x\n", f); abort(); }
  return open(p, l, mode);
}
int c_fcntl(int fd, int what, long v) {
  if (what != F_SETFD) abort();
  return fcntl(fd, what, v);
}
// the arguments past the named ones are on the
// stack; what is in their registers is spoiled
int m_open(void), m_fcntl(void), m_snprintf(void);
// `snprintf` over the slots of 8 bytes that macOS
// passes: each part of the format goes alone
int c_snprintf(char *to, size_t n, const char *f, const uint64_t *v) {
  size_t at = 0;
  while (*f) {
    char one[64], text[2048], *o = one;
    int longs = 0, got;
    if (*f != '%') { one[0] = *f++; one[1] = 0; strcpy(text, one); got = 1; }
    else {
      do {
        // a precision given as an argument
        if (*f == '*') o += sprintf(o, "%d", (int)*v++), f++;
        else *o++ = *f++;
        if (*f == 'l' || *f == 'z' || *f == 'j') longs = 1;
      } while (*f && !strchr("diouxXcsfeEgGp%", *f) && o < one + 40);
      char k = *f++;
      *o++ = k; *o = 0;
      if (k == '%') got = snprintf(text, sizeof text, "%%");
      else if (strchr("feEgG", k)) {
        double d;
        memcpy(&d, v++, 8);
        got = snprintf(text, sizeof text, one, d);
      } else if (k == 's' || k == 'p' || longs)
        got = snprintf(text, sizeof text, one, *v++);
      else got = snprintf(text, sizeof text, one, (int)*v++);
      if (got >= (int)sizeof text) abort();
    }
    for (int i = 0; i < got; i++, at++)
      if (at + 1 < n) to[at] = text[i];
  }
  if (n) to[at < n ? at : n - 1] = 0;
  return at;
}
__asm__(".text\n"
        "m_open: ldr x2, [sp]\n b c_open\n"
        "m_fcntl: ldr x2, [sp]\n b c_fcntl\n"
        "m_snprintf: mov x3, sp\n b c_snprintf\n");
static void *m_mmap(void *a, size_t n, int p, int f, int fd, off_t o) {
  // MAP_NORESERVE is 0x40 there
  if ((f & ~0x40) != 0x1002) abort();
  int g = MAP_PRIVATE | MAP_ANONYMOUS;
  return mmap(a, n, p, f & 0x40 ? g | MAP_NORESERVE : g, fd, o);
}
static int m_clock(int c, void *t) {
  if (c != 0 && c != 6) abort();
  return clock_gettime(c == 6 ? CLOCK_MONOTONIC : CLOCK_REALTIME, t);
}

// Of the signals only a broken pipe is ignored and given
// back, which `run` needs. The others and their timer do
// nothing: Ctrl+C ends a program as it ends this one.
static int m_sigaction(int sig, const uint64_t *act, uint64_t *old) {
  static uint64_t pipe_was;
  if (sig != SIGPIPE) return 0;
  if (old) { old[0] = pipe_was; old[1] = 0; }
  if (act) {
    pipe_was = act[0];
    signal(SIGPIPE, act[0] == 1 ? SIG_IGN : SIG_DFL);
  }
  return 0;
}
static void *m_stackaddr(pthread_t t) {
  pthread_attr_t a; void *low; size_t n;
  pthread_getattr_np(t, &a);
  pthread_attr_getstack(&a, &low, &n);
  pthread_attr_destroy(&a);
  return (char *)low + n;
}
static size_t m_stacksize(pthread_t t) {
  pthread_attr_t a; void *low; size_t n;
  pthread_getattr_np(t, &a);
  pthread_attr_getstack(&a, &low, &n);
  pthread_attr_destroy(&a);
  return n;
}
static int m_nothing(void) { return 0; }

#ifdef PROBE
// the functions of c-probe.c, see check-cabi.sh
#define PROBES(X) X(words) X(floats) X(backI8) X(backU8) X(backI16) \
  X(backBool) X(backF32) X(backF64) X(extras) X(named) X(even) X(deep) \
  X(viaWords) X(viaFloats) X(viaI8) X(viaU16) X(viaBool) X(viaF32) \
  X(viaF64) X(keeps) X(nest) X(sizeOfMixed) X(readMixed) X(fillMixed) \
  X(viaMixed)
#define DECL(n) void probe_##n(void) __asm__("_" #n);
PROBES(DECL)
#endif

static const struct { const char *name; void *f; } names[] = {
#define SAME(n) {"_" #n, (void *)n},
  SAME(atexit) SAME(calloc) SAME(chmod) SAME(close) SAME(closedir)
  SAME(dup2) SAME(execvp) SAME(exit) SAME(fmod) SAME(fork) SAME(free)
  SAME(getcwd) SAME(getentropy) SAME(getenv) SAME(getrlimit)
  SAME(isatty) SAME(malloc) SAME(memcmp) SAME(memcpy) SAME(memmove)
  SAME(memset) SAME(mkdir) SAME(mkdtemp) SAME(mkstemps) SAME(mprotect)
  SAME(munmap) SAME(nanosleep) SAME(opendir) SAME(pipe) SAME(poll) SAME(pow)
  SAME(posix_memalign) SAME(aligned_alloc) SAME(pread) SAME(pthread_join)
  SAME(read)
  SAME(realloc) SAME(realpath) SAME(remove) SAME(rename) SAME(strerror)
  SAME(strlen) SAME(strtod) SAME(strtof) SAME(waitpid) SAME(write)
  {"__exit", (void *)_exit}, {"___error", (void *)__errno_location},
  {"_malloc_size", (void *)malloc_usable_size},
  {"_stat", (void *)m_stat}, {"_lstat", (void *)m_lstat},
  {"_fstat", (void *)m_fstat}, {"_readdir", (void *)m_readdir},
  {"_open", (void *)m_open}, {"_fcntl", (void *)m_fcntl},
  {"_snprintf", (void *)m_snprintf}, {"_mmap", (void *)m_mmap},
  {"_clock_gettime", (void *)m_clock}, SAME(kill)
  {"_sigaction", (void *)m_sigaction}, {"_sigaltstack", (void *)m_nothing},
  {"_setitimer", (void *)m_nothing},
  {"_pthread_sigmask", (void *)m_nothing},
  SAME(abs) SAME(labs) SAME(atoi) SAME(atoll) SAME(toupper) SAME(tolower)
  SAME(sqrt) SAME(sqrtf) SAME(powf) SAME(ldexp) SAME(frexp) SAME(fma)
  SAME(hypot) SAME(htons) SAME(strtol) SAME(strtoul) SAME(strncmp)
  SAME(modff) SAME(modf) SAME(chdir) SAME(qsort) SAME(bsearch)
  SAME(puts) SAME(mktime) SAME(gmtime) SAME(usleep) SAME(sched_yield)
  {"_pthread_key_create", (void *)pthread_key_create},
  {"_pthread_getspecific", (void *)pthread_getspecific},
  SAME(pthread_self)
  {"_pthread_get_stackaddr_np", (void *)m_stackaddr},
  {"_pthread_get_stacksize_np", (void *)m_stacksize},
  {"_pthread_setspecific", (void *)pthread_setspecific},
  {"_pthread_create", (void *)pthread_create},
  {"_pthread_join", (void *)pthread_join},
  SAME(pthread_attr_init) SAME(pthread_attr_destroy)
  SAME(pthread_attr_setstacksize)
  SAME(strcmp) SAME(strdup) SAME(setenv) SAME(strcpy) SAME(strncpy)
#ifdef PROBE
#define NAME(n) {"_" #n, (void *)probe_##n},
  PROBES(NAME)
#endif
};

static void die(const char *t, const char *x) {
  fprintf(stderr, "macho-run: %s %s\n", t, x);
  exit(125);
}
static uint64_t find(const char *n) {
  for (size_t i = 0; i < sizeof names / sizeof *names; i++)
    if (!strcmp(names[i].name, n)) return (uint64_t)names[i].f;
  die("no function here for", n);
  return 0;
}
#define U32(p, at) (*(const uint32_t *)((const char *)(p) + (at)))
#define U64(p, at) (*(const uint64_t *)((const char *)(p) + (at)))
#define U16(p, at) (*(const uint16_t *)((const char *)(p) + (at)))

int main(int argc, char **argv) {
  if (argc < 2) die("which", "program?");
  int fd = open(argv[1], O_RDONLY);
  struct stat st;
  if (fd < 0 || fstat(fd, &st)) die("cannot read", argv[1]);
  char *f = malloc(st.st_size);
  if (read(fd, f, st.st_size) != st.st_size) die("cannot read", argv[1]);
  close(fd);
  if (U32(f, 0) != 0xfeedfacf || U32(f, 4) != 0x0100000c) die("not arm64", "");
  const uint64_t base = 0x100000000;
  uint64_t end = 0, entry = 0;
  const char *c, *fix = 0;
  uint32_t n = U32(f, 16);
  c = f + 32;
  for (uint32_t i = 0; i < n; c += U32(c, 4), i++)
    if (U32(c, 0) == 0x19 && U64(c, 24) >= base &&
        U64(c, 24) + U64(c, 32) - base > end)
      end = U64(c, 24) + U64(c, 32) - base;
  char *m = mmap(0, end, PROT_READ | PROT_WRITE,
                 MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
  c = f + 32;
  for (uint32_t i = 0; i < n; c += U32(c, 4), i++) {
    uint32_t cmd = U32(c, 0);
    if (cmd == 0x19 && U64(c, 24) >= base)
      memcpy(m + (U64(c, 24) - base), f + U64(c, 40), U64(c, 48));
    if (cmd == 0x80000034) fix = f + U32(c, 8);
    if (cmd == 0x80000028) entry = U64(c, 8);
  }
  if (!entry) die("no", "LC_MAIN");
  if (fix) {
    const char *starts = fix + U32(fix, 4), *imps = fix + U32(fix, 8);
    const char *syms = fix + U32(fix, 12);
    if (U32(fix, 20) != 1) die("another format of", "imports");
    for (uint32_t s = 0; s < U32(starts, 0); s++) {
      uint32_t off = U32(starts, 4 + 4 * s);
      if (!off) continue;
      const char *g = starts + off;
      uint16_t page = U16(g, 4), format = U16(g, 6);
      if (format != 2 && format != 6) die("another format of", "pointers");
      for (int p = 0; p < U16(g, 20); p++) {
        uint16_t at = U16(g, 22 + 2 * p);
        if (at == 0xffff) continue;
        char *q = m + U64(g, 8) + (uint64_t)p * page + at;
        for (;;) {
          uint64_t v = *(uint64_t *)q;
          uint32_t next = (v >> 51) & 0xfff;
          if (v >> 63) {
            uint32_t im = U32(imps, 4 * (v & 0xffffff));
            *(uint64_t *)q = find(syms + (im >> 9)) + ((v >> 24) & 0xff);
          } else {
            uint64_t to = v & 0xfffffffff;
            *(uint64_t *)q = (uint64_t)m + (format == 2 ? to - base : to);
          }
          if (!next) break;
          q += 4 * next;
        }
      }
    }
  }
  c = f + 32;
  for (uint32_t i = 0; i < n; c += U32(c, 4), i++)
    if (U32(c, 0) == 0x19 && U64(c, 24) >= base) {
      int p = U32(c, 60), q = p & 3;
      if (p & 4) q |= PROT_EXEC;
      // SG_READ_ONLY: read only once fixed up
      if (U32(c, 68) & 0x10) q &= ~PROT_WRITE;
      if (mprotect(m + (U64(c, 24) - base), U64(c, 32), q))
        die("cannot protect", c + 8);
    }
  __builtin___clear_cache(m, m + end);
  int (*start)(int, char **, char **) = (void *)(m + entry);
  extern char **environ;
  exit(start(argc - 1, argv + 1, environ));
}
