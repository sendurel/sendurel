/* compiler/machine/scripts/sign-probe.c
   Writes over return addresses on the stack of
   a program for ARM64, to see that it stops
   (check-signed.sh).

   On Linux it is a library loaded before those
   of the program (LD_PRELOAD). At the first
   `write` of the program it goes up the frames
   by x29 and looks at the saved return address
   of each frame of the program's own code.
   SIGN_PROBE says what it does:
     look   says how many have a signature: all
            but the last, which the C library
            wrote when it called `main`
     strip  takes the signature off the first:
            the address itself stays right
     swap   puts the signed address of another
            frame there
   The program must go on after `look`, and stop
   at the return after the other two.
   sign-probe-win.c does the same on Windows. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>
#define PLAIN(v) ((v) & 0xffffffffffffULL)
#define MOST 64

/* what is done to the `n` words found, which
   `v` holds */
static int change(const char *what, int n, uint64_t *v)
{
    int with = 0, i;
    for (i = 0; i < n; i++)
        with += v[i] != PLAIN(v[i]);
    fprintf(stderr, "frames %d, signed %d\n", n, with);
    fflush(stderr);
    if (n < 2)
        exit(3);
    if (!strcmp(what, "strip")) {
        v[0] = PLAIN(v[0]);
        return 1;
    }
    if (!strcmp(what, "swap")) {
        for (i = 1; i < n; i++)
            if (PLAIN(v[i]) != PLAIN(v[0])) {
                v[0] = v[i];
                return 1;
            }
        exit(3);
    }
    return 0;
}


static uint64_t lo, hi;
static void range(void)
{
    /* the code of the program: its first
       mapping that can run */
    char line[512], self[256];
    long k = readlink("/proc/self/exe", self, sizeof self - 1);
    FILE *f = fopen("/proc/self/maps", "r");
    if (k < 0 || !f)
        exit(3);
    self[k] = 0;
    while (fgets(line, sizeof line, f)) {
        unsigned long long a, b;
        char p[8];
        if (sscanf(line, "%llx-%llx %7s", &a, &b, p) == 3 &&
            p[2] == 'x' && strstr(line, self)) {
            lo = a;
            hi = b;
            break;
        }
    }
    fclose(f);
}

ssize_t write(int fd, const void *p, size_t n)
{
    static int done;
    const char *what = getenv("SIGN_PROBE");
    if (!done && what) {
        uint64_t *at[MOST], v[MOST];
        uint64_t *fp = __builtin_frame_address(0);
        int k = 0;
        done = 1;
        range();
        while (fp && k < MOST) {
            uint64_t r = PLAIN(fp[1]);
            /* the frame of this function has the
               address in the program's code that C
               was called from; the ones after are
               the program's own */
            if (r >= lo && r < hi && fp != __builtin_frame_address(0)) {
                at[k] = fp + 1;
                v[k++] = fp[1];
            }
            if ((uint64_t)fp[0] <= (uint64_t)fp)
                break;
            fp = (uint64_t *)fp[0];
        }
        if (change(what, k, v))
            *at[0] = v[0];
    }
    return syscall(SYS_write, fd, p, n);
}
