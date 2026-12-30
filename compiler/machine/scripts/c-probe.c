// compiler/machine/scripts/c-probe.c
// Functions with awkward signatures, built by the
// C compiler of a target, which
// compiler/machine/tests/cabi.d/probe.sndl calls.
// Each folds its arguments into a number, so one
// that arrives wrong shows. Used by check-cabi.sh.
// It keeps no data and calls no library, because
// for macOS only its code is taken.
#ifdef _WIN32
#define API __declspec(dllexport)
int _fltused = 0;
#else
#define API __attribute__((visibility("default")))
#endif
#define IN static inline __attribute__((always_inline))
typedef long long i64;

IN i64 mix(i64 h, i64 v) { return (h * 31 + v) % 1000000007; }
IN i64 mixf(i64 h, double v) { return mix(h, (i64)(v * 8)); }

// more words than any target has registers, of
// every width, with the narrow ones on the stack
API i64 words(signed char a, unsigned char b, short c,
              unsigned short d, int e, unsigned f, i64 g,
              i64 h, signed char i, short j, int k,
              unsigned char l, i64 m, _Bool n, int o) {
  i64 r = mix(mix(mix(mix(0, a), b), c), d);
  r = mix(mix(mix(mix(r, e), f), g), h);
  r = mix(mix(mix(mix(r, i), j), k), l);
  return mix(mix(mix(r, m), n), o);
}

// floats and words that share positions, more
// than eight floats, singles on the stack
API i64 floats(double a, int b, float c, i64 d, double e,
               float f, float g, double h, float i, float j,
               float k, double l, float m, signed char n,
               int o, int p, int q, int s, float t) {
  i64 r = mixf(mix(mixf(mix(mixf(0, a), b), c), d), e);
  r = mixf(mixf(mixf(mixf(mixf(r, f), g), h), i), j);
  r = mixf(mixf(mixf(r, k), l), m);
  r = mix(mix(mix(mix(mix(r, n), o), p), q), s);
  return mixf(r, t);
}

// the results
API signed char backI8(int x) { return (signed char)x; }
API unsigned char backU8(int x) { return (unsigned char)x; }
API short backI16(int x) { return (short)x; }
API _Bool backBool(int x) { return x != 0; }
API float backF32(float x) { return x * 0.5f; }
API double backF64(double x) { return x * 0.5; }

// `kinds` names each argument after it: i an
// int, l 64 bits, d a double, s a text
API i64 extras(const char *kinds, ...) {
  __builtin_va_list v;
  __builtin_va_start(v, kinds);
  i64 r = 0;
  for (; *kinds; kinds++) {
    if (*kinds == 'i') r = mix(r, __builtin_va_arg(v, int));
    if (*kinds == 'l') r = mix(r, __builtin_va_arg(v, i64));
    if (*kinds == 'd') r = mixf(r, __builtin_va_arg(v, double));
    if (*kinds == 's')
      r = mix(r, __builtin_va_arg(v, const char *)[0]);
  }
  __builtin_va_end(v);
  return r;
}
// named floats and words before the rest
API i64 named(double a, int b, float c, int n, ...) {
  __builtin_va_list v;
  __builtin_va_start(v, n);
  i64 r = mixf(mix(mixf(0, a), b), c);
  for (; n > 0; n--) {
    r = mixf(r, __builtin_va_arg(v, double));
    r = mix(r, __builtin_va_arg(v, int));
  }
  __builtin_va_end(v);
  return r;
}

// the stack at the entry of a function is even
// to 16 bytes, whatever is passed on it
API int even(int a, int b, int c, int d, int e, int f,
             int g, int h, int i) {
  return (int)((unsigned long long)__builtin_frame_address(0) & 15)
         + a + b + c + d + e + f + g + h + i;
}

// uses `kb` KB of stack, and writes all of it
__attribute__((noinline))
API int deep(int kb) {
  volatile char room[1024];
  for (int i = 0; i < 1024; i += 64) room[i] = (char)kb;
  if (kb <= 1) return room[64];
  return deep(kb - 1) + room[0] - (char)kb;
}

// ---- calls back

// The same calls through `cb`, which passes them on
// to the function above: 1 when it gives the same.
typedef i64 (*Words)(signed char, unsigned char, short,
                     unsigned short, int, unsigned, i64, i64,
                     signed char, short, int, unsigned char,
                     i64, _Bool, int);
API int viaWords(Words cb) {
  i64 want = words(-1, 200, -300, 60000, -70000, 4000000000u,
                   5000000000, -6, -8, -900, 100000, 250,
                   7000000000, 1, -3);
  return cb(-1, 200, -300, 60000, -70000, 4000000000u,
            5000000000, -6, -8, -900, 100000, 250,
            7000000000, 1, -3) == want;
}
typedef i64 (*Floats)(double, int, float, i64, double, float,
                      float, double, float, float, float, double,
                      float, signed char, int, int, int, int,
                      float);
API int viaFloats(Floats cb) {
  i64 want = floats(0.5, 1, 1.5f, -2, 2.5, 3.5f, 4.5f, 5.5, 6.5f,
                    7.5f, 8.5f, 9.5, 10.5f, -7, 11, 12, 13, -3,
                    14.5f);
  return cb(0.5, 1, 1.5f, -2, 2.5, 3.5f, 4.5f, 5.5, 6.5f, 7.5f,
            8.5f, 9.5, 10.5f, -7, 11, 12, 13, -3, 14.5f) == want;
}
// narrow results: the bits above are open
API int viaI8(signed char (*cb)(int), int x) { return cb(x); }
API int viaU16(unsigned short (*cb)(int), int x) { return cb(x); }
API int viaBool(_Bool (*cb)(int), int x) { return cb(x) ? 7 : 8; }
API double viaF32(float (*cb)(float), float x) { return cb(x) * 2; }
API double viaF64(double (*cb)(double), double x) { return cb(x) * 2; }

// More values than the registers that a call keeps
// hold are live over the calls of `cb`, floats too:
// 1 when each is as it was.
API int keeps(double (*cb)(double), i64 n, double x) {
  i64 a = n + 1, b = n * 3, c = n ^ 77, d = n - 9, e = n * n;
  double p = x + 1, q = x * 3, r = x - 7, s = x * x, t = x / 3;
  double u = x + 9, v = x * 5, w = x - 11, y = x * 7, z = x / 7;
  double sum = 0;
  for (int i = 0; i < 3; i++) {
    sum += cb(p * i + q) + a + b;
    p += q; r += s; t += u; v += w; y += z;
    a += b; c += d; e += a;
  }
  i64 a2 = n + 1, b2 = n * 3, c2 = n ^ 77, d2 = n - 9, e2 = n * n;
  double p2 = x + 1, q2 = x * 3, r2 = x - 7, s2 = x * x, t2 = x / 3;
  double u2 = x + 9, v2 = x * 5, w2 = x - 11, y2 = x * 7, z2 = x / 7;
  for (int i = 0; i < 3; i++) {
    p2 += q2; r2 += s2; t2 += u2; v2 += w2; y2 += z2;
    a2 += b2; c2 += d2; e2 += a2;
  }
  return sum != 0 && a == a2 && c == c2 && e == e2 && p == p2
         && r == r2 && t == t2 && v == v2 && y == y2;
}

// C calls `cb`, which calls this again, `n` deep
API int nest(int (*cb)(int), int n) {
  volatile char room[200];
  room[n % 200] = 1;
  return n == 0 ? 0 : cb(n - 1) + room[n % 200];
}

// ---- a struct

typedef struct { char tag; short size; } Inner;
typedef struct {
  signed char a; short b; _Bool c; int d; char e; double f;
  float g; const char *h; Inner in; long l; unsigned char z;
} Mixed;
API int sizeOfMixed(void) { return sizeof(Mixed); }
API i64 readMixed(const Mixed *m) {
  i64 r = mix(mix(mix(mix(mix(0, m->a), m->b), m->c), m->d), m->e);
  r = mix(mixf(mixf(r, m->f), m->g), m->h ? m->h[0] : 0);
  return mix(mix(mix(mix(r, m->in.tag), m->in.size), m->l), m->z);
}
// each byte that is padding is made another first
API void fillMixed(Mixed *m, const char *text, int n) {
  volatile char *b = (volatile char *)m;
  for (unsigned i = 0; i < sizeof *m; i++) b[i] = (char)0xa5;
  m->a = -5; m->b = -300; m->c = 1; m->d = n; m->e = 'e';
  m->f = 2.5; m->g = 0.25f; m->h = text; m->in.tag = 3;
  m->in.size = -400; m->l = n * 2L; m->z = 250;
}
API int viaMixed(int (*cb)(Mixed *), Mixed *m) { return cb(m); }
