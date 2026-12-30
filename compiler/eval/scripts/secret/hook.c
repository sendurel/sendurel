/* compiler/eval/scripts/secret/hook.c
   A hook on free for check-secret.sh: it reports
   each freed block that holds the marker. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <malloc.h>
#include <string.h>
#include <unistd.h>

static void (*real_free)(void *) = 0;
static const char mark[] = "QZXQZXQZXmarkQZX";

void free(void *p) {
  if (!real_free)
    real_free = (void (*)(void *))dlsym(RTLD_NEXT, "free");
  if (p) {
    size_t n = malloc_usable_size(p);
    if (n >= 16 && memmem(p, n, mark, 16)) {
      static const char msg[] =
        "hook: a freed block holds the marker\n";
      write(2, msg, sizeof msg - 1);
    }
  }
  real_free(p);
}
