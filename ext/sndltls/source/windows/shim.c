// ext/sndltls/source/windows/shim.c
// Names that the start files of MinGW give a
// program, and a program of Sendurel lacks.
int _crt_atexit(void (*f)(void));
void abort(void);

int atexit(void (*f)(void)) { return _crt_atexit(f); }

// the library's C is built without the guard of
// the stack; these stand for what still names it
unsigned long long __stack_chk_guard = 0x595e9fbd94fda766ULL;
void __stack_chk_fail(void) { abort(); }
