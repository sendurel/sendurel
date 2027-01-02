// compiler/machine/scripts/race-marks.c
// Tells helgrind what our own locks and counts
// do. check-threads.py builds it as a library
// that is loaded before the C library of a
// program for linux-x64-glibc, and gives the
// program a runtime in which each atomic step
// calls `mprotect(a, 0, mark)`: no program does
// that otherwise. gcc -shared -fPIC -O2.
#define _GNU_SOURCE
#include <stddef.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <valgrind/helgrind.h>
#include <valgrind/valgrind.h>

enum { BEFORE = 0x535101, AFTER = 0x535102, FORGET = 0x535103,
  FRESH = 0x535104 };
// the low half of the header of a cell with weak
// references: kCell() and weakCase() of mem.sndl
enum { CELL_WITH_WEAK = 6 * 4096 + 4094 };

// The count of a cell with weak references that this
// thread dropped last. A `Weak` may still read it,
// by an atomic step (weakTake), until the thread has
// cleared the word of the weak reference (weakEnd):
// no race with the 1 written here. The next mark at
// a third word comes after that, and before another
// thread can have the block: from there the count
// is looked at again.
static __thread int *ended;
static __thread void *endedWord;

static void lookAgain(void) {
  if (ended == NULL) return;
  VALGRIND_HG_ENABLE_CHECKING(ended, 4);
  ended = NULL;
}

int mprotect(void *a, size_t n, int prot) {
  if (n == 0 && a != endedWord && a != ended) lookAgain();
  if (n == 0 && prot == BEFORE) { ANNOTATE_HAPPENS_BEFORE(a); return 0; }
  if (n == 0 && prot == AFTER) { ANNOTATE_HAPPENS_AFTER(a); return 0; }
  if (n == 0 && prot == FORGET) {
    ANNOTATE_HAPPENS_AFTER(a);
    ANNOTATE_HAPPENS_BEFORE_FORGET_ALL(a);
    return 0;
  }
  // a word that only this thread has from here on
  if (n == 0 && prot == FRESH) { VALGRIND_HG_ENABLE_CHECKING(a, 8); return 0; }
  long r = syscall(SYS_mprotect, a, n, prot);
  // helgrind looks away from pages that were
  // mapped with no access, as the region of small
  // blocks is, also once they are made ready
  if (r == 0 && (prot & 3) == 3) VALGRIND_HG_ENABLE_CHECKING(a, n);
  return (int)r;
}

// A stack of a task: without this valgrind takes
// a switch to one nearby for a stack that grew,
// and forgets what it knew of the words between.
void *mmap(void *a, size_t n, int prot, int flags, int fd, off_t off) {
  void *p = (void *)syscall(SYS_mmap, a, n, prot, flags, fd, off);
  if (p != MAP_FAILED && prot == 3 && fd == -1)
    (void)VALGRIND_STACK_REGISTER(p, (char *)p + n - 1);
  return p;
}

// `sndl_dec` of the program, called in place of it:
// what a thread did with a shared object comes
// before the thread that drops the last count
// frees it. A shared object (a count below zero)
// is counted here, since the original looks at
// the count again after any mark set before it.
// The last holder has the object for itself: it
// goes on in the original with a count of 1.
// 1 when the original is still to be called.
// `sndl_dec` has its object in r11 and keeps every
// register, so this does too.
long sndl_race_dec(char *p) {
  if ((size_t)p < 0x1000) return 1;
  int *count = (int *)(p + 4);
  int n = *(volatile int *)count;
  if (n >= 0 || n <= -0x40000000) return 1;
  lookAgain();
  // the count itself is the business of the atomic
  // steps: helgrind takes one for a plain read
  VALGRIND_HG_DISABLE_CHECKING(count, 4);
  ANNOTATE_HAPPENS_BEFORE(count);
  if (__atomic_fetch_add(count, 1, __ATOMIC_SEQ_CST) != -1) return 0;
  ANNOTATE_HAPPENS_AFTER(count);
  if ((*(int *)p & 0xffff) == CELL_WITH_WEAK) {
    ended = count;
    endedWord = *(char **)(p + 16) + 8;
  } else
    VALGRIND_HG_ENABLE_CHECKING(count, 4);
  *(volatile int *)count = 1;
  return 1;
}

__asm__(
  ".text\n"
  ".globl _vgw00000ZU_NONE_sndl_dec\n"
  ".type _vgw00000ZU_NONE_sndl_dec, @function\n"
  "_vgw00000ZU_NONE_sndl_dec:\n"
  "  push %rbp\n  mov %rsp, %rbp\n"
  "  push %rax\n  push %rbx\n  push %rcx\n  push %rdx\n"
  "  push %rsi\n  push %rdi\n  push %r8\n  push %r9\n"
  "  push %r10\n  push %r11\n"
  "  sub $256, %rsp\n  and $-16, %rsp\n"
  "  movdqu %xmm0, 0(%rsp)\n  movdqu %xmm1, 16(%rsp)\n"
  "  movdqu %xmm2, 32(%rsp)\n  movdqu %xmm3, 48(%rsp)\n"
  "  movdqu %xmm4, 64(%rsp)\n  movdqu %xmm5, 80(%rsp)\n"
  "  movdqu %xmm6, 96(%rsp)\n  movdqu %xmm7, 112(%rsp)\n"
  "  movdqu %xmm8, 128(%rsp)\n  movdqu %xmm9, 144(%rsp)\n"
  "  movdqu %xmm10, 160(%rsp)\n  movdqu %xmm11, 176(%rsp)\n"
  "  movdqu %xmm12, 192(%rsp)\n  movdqu %xmm13, 208(%rsp)\n"
  "  movdqu %xmm14, 224(%rsp)\n  movdqu %xmm15, 240(%rsp)\n"
  // valgrind's word for "the function that this
  // one stands for": its address in rax
  "  rolq $3, %rdi\n  rolq $13, %rdi\n"
  "  rolq $61, %rdi\n  rolq $51, %rdi\n"
  "  xchgq %rcx, %rcx\n"
  "  push %rax\n  push %rax\n"
  "  mov %r11, %rdi\n"
  "  call sndl_race_dec@PLT\n"
  "  mov %rax, %r11\n"
  "  pop %rax\n  pop %rax\n"
  "  test %r11, %r11\n"
  "  movdqu 0(%rsp), %xmm0\n  movdqu 16(%rsp), %xmm1\n"
  "  movdqu 32(%rsp), %xmm2\n  movdqu 48(%rsp), %xmm3\n"
  "  movdqu 64(%rsp), %xmm4\n  movdqu 80(%rsp), %xmm5\n"
  "  movdqu 96(%rsp), %xmm6\n  movdqu 112(%rsp), %xmm7\n"
  "  movdqu 128(%rsp), %xmm8\n  movdqu 144(%rsp), %xmm9\n"
  "  movdqu 160(%rsp), %xmm10\n  movdqu 176(%rsp), %xmm11\n"
  "  movdqu 192(%rsp), %xmm12\n  movdqu 208(%rsp), %xmm13\n"
  "  movdqu 224(%rsp), %xmm14\n  movdqu 240(%rsp), %xmm15\n"
  "  mov -16(%rbp), %rbx\n  mov -24(%rbp), %rcx\n"
  "  mov -32(%rbp), %rdx\n  mov -40(%rbp), %rsi\n"
  "  mov -48(%rbp), %rdi\n  mov -56(%rbp), %r8\n"
  "  mov -64(%rbp), %r9\n  mov -72(%rbp), %r10\n"
  "  mov -80(%rbp), %r11\n"
  "  lea -16(%rbp), %rsp\n  mov (%rbp), %rbp\n"
  "  jz 1f\n"
  // the original, called with valgrind's word for
  // "do not come back here": its address in rax
  "  rolq $3, %rdi\n  rolq $13, %rdi\n"
  "  rolq $61, %rdi\n  rolq $51, %rdi\n"
  "  xchgq %rdx, %rdx\n"
  "1:\n"
  "  mov 8(%rsp), %rax\n"
  "  lea 24(%rsp), %rsp\n"
  "  ret\n"
  // valgrind passes over a name with no size
  ".size _vgw00000ZU_NONE_sndl_dec, .-_vgw00000ZU_NONE_sndl_dec\n"
);
