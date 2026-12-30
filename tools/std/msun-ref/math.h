#ifndef REF_MATH_H
#define REF_MATH_H
#include <sys/types.h>
#include <stdint.h>
typedef double double_t; typedef double __double_t;
typedef float float_t; typedef float __float_t;
double exp(double),log(double),log2(double),log10(double),cbrt(double),hypot(double,double),sin(double),cos(double),tan(double),asin(double),acos(double),atan(double),atan2(double,double),sinh(double),cosh(double),tanh(double),expm1(double),sqrt(double),scalbn(double,int),floor(double),fabs(double),copysign(double,double),pow(double,double);
double erf(double),erfc(double),lgamma_r(double,int*),tgamma(double),j0(double),j1(double),jn(int,double),y0(double),y1(double),yn(int,double);
double sinpi(double),cospi(double),ceil(double),frexp(double,int*),ldexp(double,int);
void sincos(double,double*,double*);
int ilogb(double);
#define isfinite(x) __builtin_isfinite(x)
#define M_PI 3.14159265358979323846
#define FP_ILOGB0 (-__INT_MAX__)
#define FP_ILOGBNAN __INT_MAX__
#define isnan(x) __builtin_isnan(x)
#define isinf(x) __builtin_isinf(x)
#define INFINITY __builtin_inf()
#define NAN __builtin_nan("")
#define HUGE_VAL __builtin_huge_val()
#endif
long double fabsl(long double);
