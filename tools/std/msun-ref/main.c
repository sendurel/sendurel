#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
double ref_exp(double),ref_log(double),ref_log2(double),ref_log10(double),ref_cbrt(double),ref_hypot(double,double),ref_sin(double),ref_cos(double),ref_tan(double),ref_asin(double),ref_acos(double),ref_atan(double),ref_atan2(double,double),ref_sinh(double),ref_cosh(double),ref_tanh(double),ref_pow(double,double);
double ref_erf(double),ref_erfc(double),ref_lgamma_r(double,int*),ref_tgamma(double);
double ref_j0(double),ref_j1(double),ref_jn(int,double),ref_y0(double),ref_y1(double),ref_yn(int,double);
/* FreeBSD's ldexp is its scalbn under another name */
double ref_scalbn(double,int);
double ref_ldexp_unused(double x,int n){return ref_scalbn(x,n);}
double ref_expm1(double),ref_log1p(double),ref_asinh(double),ref_acosh(double),ref_atanh(double),ref_exp2(double);
int main(int argc,char**argv){
  char name[32]; char a[64],b[64];
  while(scanf("%31s %63s %63s",name,a,b)==3){
    double x=strtod(a,0),y=strtod(b,0),r;
    if(!strcmp(name,"expm1"))r=ref_expm1(x);else if(!strcmp(name,"log1p"))r=ref_log1p(x);else if(!strcmp(name,"asinh"))r=ref_asinh(x);
    else if(!strcmp(name,"acosh"))r=ref_acosh(x);else if(!strcmp(name,"atanh"))r=ref_atanh(x);else if(!strcmp(name,"exp2"))r=ref_exp2(x);else
    if(!strcmp(name,"exp"))r=ref_exp(x);else if(!strcmp(name,"ln"))r=ref_log(x);else if(!strcmp(name,"log2"))r=ref_log2(x);
    else if(!strcmp(name,"log10"))r=ref_log10(x);else if(!strcmp(name,"cbrt"))r=ref_cbrt(x);else if(!strcmp(name,"hypot"))r=ref_hypot(x,y);
    else if(!strcmp(name,"sin"))r=ref_sin(x);else if(!strcmp(name,"cos"))r=ref_cos(x);else if(!strcmp(name,"tan"))r=ref_tan(x);
    else if(!strcmp(name,"asin"))r=ref_asin(x);else if(!strcmp(name,"acos"))r=ref_acos(x);else if(!strcmp(name,"atan"))r=ref_atan(x);
    else if(!strcmp(name,"atan2"))r=ref_atan2(x,y);else if(!strcmp(name,"sinh"))r=ref_sinh(x);else if(!strcmp(name,"cosh"))r=ref_cosh(x);
    else if(!strcmp(name,"tanh"))r=ref_tanh(x);else if(!strcmp(name,"pow"))r=ref_pow(x,y);
    else if(!strcmp(name,"erf"))r=ref_erf(x);else if(!strcmp(name,"erfc"))r=ref_erfc(x);
    else if(!strcmp(name,"lnGamma")){int s;r=ref_lgamma_r(x,&s);}
    else if(!strcmp(name,"gammaSign")){int s;ref_lgamma_r(x,&s);r=s;}
    else if(!strcmp(name,"gamma"))r=ref_tgamma(x);
    else if(!strcmp(name,"besselJ0"))r=ref_j0(x);else if(!strcmp(name,"besselJ1"))r=ref_j1(x);
    else if(!strcmp(name,"besselY0"))r=ref_y0(x);else if(!strcmp(name,"besselY1"))r=ref_y1(x);
    else if(!strcmp(name,"besselJ"))r=ref_jn((int)x,y);else if(!strcmp(name,"besselY"))r=ref_yn((int)x,y);
    else {printf("? %s\n",name);continue;}
    uint64_t u; memcpy(&u,&r,8);
    printf("%s %s %s %.17g %016llx\n",name,a,b,r,(unsigned long long)u);
  }
  return 0;
}
