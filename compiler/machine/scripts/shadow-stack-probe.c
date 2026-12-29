// Ways to switch shadow stacks on Windows, tried
// and timed. The program starts itself with
// shadow stacks off, on, and strict. Build:
//   x86_64-w64-mingw32-gcc -O2 -o probe.exe \
//     shadow-stack-probe.c
#define _WIN32_WINNT 0x0A00
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#define N 2000000
typedef unsigned long long u64;
static u64 rdssp(void){u64 x=0;__asm__ volatile("rdsspq %0":"+r"(x));return x;}
static double now(void){LARGE_INTEGER f,c;QueryPerformanceFrequency(&f);QueryPerformanceCounter(&c);return (double)c.QuadPart*1e9/f.QuadPart;}
static void *mainf,*fib; static volatile long nf;
static volatile u64 token; // where the fiber's token is
static u64 scan(u64 s){for(int i=1;i<200;i++){u64 a=s-8*i;if(*(volatile u64*)a==((a+8)|1))return a;}return 0;}
static volatile u64 fssp;
static VOID CALLBACK holder(void*p){fssp=rdssp();for(;;)SwitchToFiber(mainf);}
static VOID CALLBACK spin(void*p){for(;;){nf++;SwitchToFiber(mainf);}}
// swtch(save rsp, new rsp, save token, new token): cet
__asm__(".globl sw_cet\nsw_cet:\n push %rbp\n push %rbx\n push %rsi\n push %rdi\n push %r12\n push %r13\n push %r14\n push %r15\n"
" rdsspq %rax\n sub $8,%rax\n mov %rax,(%r8)\n mov %rsp,(%rcx)\n"
" mov (%r9),%r9\n rstorssp (%r9)\n saveprevssp\n mov %rdx,%rsp\n"
" pop %r15\n pop %r14\n pop %r13\n pop %r12\n pop %rdi\n pop %rsi\n pop %rbx\n pop %rbp\n ret\n"
".globl sw_first\nsw_first:\n push %rbp\n push %rbx\n push %rsi\n push %rdi\n push %r12\n push %r13\n push %r14\n push %r15\n"
" rdsspq %rax\n sub $8,%rax\n mov %rax,(%r8)\n mov %rsp,(%rcx)\n"
" mov (%r9),%r9\n rstorssp (%r9)\n saveprevssp\n mov %rdx,%rsp\n sub $32,%rsp\n call body\n ud2\n"
".globl sw_plain\nsw_plain:\n push %rbp\n push %rbx\n push %rsi\n push %rdi\n push %r12\n push %r13\n push %r14\n push %r15\n"
" mov %rsp,(%rcx)\n mov %rdx,%rsp\n"
" pop %r15\n pop %r14\n pop %r13\n pop %r12\n pop %rdi\n pop %rsi\n pop %rbx\n pop %rbp\n ret\n"
".globl pl_first\npl_first:\n push %rbp\n push %rbx\n push %rsi\n push %rdi\n push %r12\n push %r13\n push %r14\n push %r15\n"
" mov %rsp,(%rcx)\n mov %rdx,%rsp\n sub $32,%rsp\n call pbody\n ud2\n"
// a landing past `n` frames: the shadow stack by incssp
".globl deep\ndeep:\n push %rbp\n mov %rsp,%rbp\n sub $32,%rsp\n test %ecx,%ecx\n je 1f\n dec %ecx\n call deep\n leave\n ret\n1: call thrower\n ud2\n"
".globl catcher\ncatcher:\n push %rbp\n mov %rsp,%rbp\n sub $48,%rsp\n mov %rbp,crbp(%rip)\n xor %eax,%eax\n rdsspq %rax\n mov %rax,cssp(%rip)\n call deep\n ud2\n"
".globl landed\nlanded: mov $7,%eax\n leave\n ret\n"
".globl thrower\nthrower:\n xor %eax,%eax\n rdsspq %rax\n test %rax,%rax\n je 2f\n mov cssp(%rip),%rdx\n sub %rax,%rdx\n shr $3,%rdx\n3: mov %rdx,%rax\n cmp $255,%rax\n jbe 4f\n mov $255,%eax\n4: incsspq %rax\n sub %rax,%rdx\n jnz 3b\n2: mov crbp(%rip),%rbp\n lea -48(%rbp),%rsp\n jmp landed\n"
".comm crbp,8\n.comm cssp,8\n");
void sw_cet(u64*,u64,volatile u64*,volatile u64*);void sw_first(u64*,u64,volatile u64*,volatile u64*);
void sw_plain(u64*,u64);void pl_first(u64*,u64);int catcher(int);
static u64 mrsp,brsp,mtok; static volatile long nb; static int chatty=1;static volatile int inside;
__attribute__((used)) void body(void) __asm__("body");
__attribute__((used)) void pbody(void) __asm__("pbody");
void body(void){for(;;){nb++;if(inside){u64 a=rdssp();void*f[3];for(int i=0;i<3;i++){f[i]=CreateFiberEx(4096,65536,0,holder,0);SwitchToFiber(f[i]);printf("  inside: a new one at %llx, token %llx\n",(u64)fssp,scan(fssp));}printf("  ssp before %llx, after %llx\n",a,rdssp());}if(chatty){void*m=VirtualAlloc(0,65536,MEM_COMMIT|MEM_RESERVE,PAGE_READWRITE);printf("  in the coroutine: ssp %llx, alloc %d\n",rdssp(),m!=0);fflush(stdout);Sleep(20);VirtualFree(m,0,MEM_RELEASE);}
 sw_cet(&brsp,mrsp,&token,&mtok);}}
void pbody(void){for(;;){nb++;sw_plain(&brsp,mrsp);}}
static void size(const char*n,u64 a){MEMORY_BASIC_INFORMATION m;u64 b=0,at;
 VirtualQuery((void*)a,&m,sizeof m);b=(u64)m.AllocationBase;printf(" shadow stack, %s: ssp %llx, allocated from %llx\n",n,a,b);
 for(at=b;VirtualQuery((void*)at,&m,sizeof m)&&(u64)m.AllocationBase==b;at+=m.RegionSize)printf("   %zu bytes, state %lx, protect %lx, type %lx\n",m.RegionSize,m.State,m.Protect,m.Type);}
static volatile int sink;static __attribute__((noinline)) int depth(int n){if(n==0)return 0;int r=depth(n-1)+1;sink=r;return r;}
static void step(void){sw_cet(&mrsp,brsp,&mtok,&token);}
static char *stk(void){char*s=VirtualAlloc(0,1<<20,MEM_COMMIT|MEM_RESERVE,PAGE_READWRITE);return s+(1<<20)-64;}
static int child(const char*name){
 setvbuf(stdout,0,_IONBF,0);
 PROCESS_MITIGATION_USER_SHADOW_STACK_POLICY p;memset(&p,0,sizeof p);
 BOOL ok=GetProcessMitigationPolicy(GetCurrentProcess(),ProcessUserShadowStackPolicy,&p,sizeof p);
 u64 s=rdssp();printf("== %s: policy ok %d flags %lx, ssp %llx\n",name,ok,(unsigned long)p.Flags,s);
 mainf=ConvertThreadToFiber(0);
 fib=CreateFiberEx(4096,65536,0,spin,0);
 double t=now();for(int i=0;i<N;i++)SwitchToFiber(fib);t=now()-t;
 printf(" SwitchToFiber, there and back: %.1f ns\n",t/N);
 t=now();for(int i=0;i<2000;i++){void*f=CreateFiberEx(4096,65536,0,holder,0);SwitchToFiber(f);DeleteFiber(f);}t=now()-t;
 printf(" make, enter once and delete a fiber: %.0f ns\n",t/2000);
 // 1000 at once
 static void*fs[1000];int k=0;for(;k<1000;k++){fs[k]=CreateFiberEx(4096,65536,0,holder,0);if(!fs[k])break;SwitchToFiber(fs[k]);}
 printf(" fibers held at once: %d\n",k);while(k)DeleteFiber(fs[--k]);
 printf(" landing past 1000 frames: ");printf("%d (7 is right)\n",catcher(1000));
 if(s){
  void*h=CreateFiberEx(4096,65536,0,holder,0);SwitchToFiber(h);
  token=scan(fssp);printf(" fiber ssp %llx, its token %llx\n",(u64)fssp,(u64)token);
  if(!token)return 3;
  sw_first(&mrsp,(u64)stk(),&mtok,&token);printf(" back, %ld\n",nb);
  step();printf(" back again, %ld\n",nb);chatty=0;
  t=now();for(int i=0;i<N;i++)step();t=now()-t;
  printf(" rstorssp switch, there and back: %.1f ns\n",t/N);
  // more shadow stacks made while one of our own is in force
  inside=1;step();inside=0;printf(" made inside a coroutine, back %ld\n",nb);
  t=now();for(int i=0;i<N;i++)step();t=now()-t;printf(" switches after that: %.1f ns\n",t/N);
  // the size of a shadow stack by the reserve of its fiber
  size("main",rdssp());
  for(int i=0;i<4;i++){SIZE_T r=(SIZE_T)65536<<(i*3);void*f=CreateFiberEx(4096,r,0,holder,0);if(!f){printf(" reserve %zu: error %lu\n",r,GetLastError());continue;}SwitchToFiber(f);char b[40];sprintf(b,"reserve %zu",r);size(b,fssp);DeleteFiber(f);printf("  deleted\n");}
  printf(" calls on main past its shadow stack: ");printf("%d frames\n",depth(30000));
 }else{
  pl_first(&mrsp,(u64)stk());
  t=now();for(int i=0;i<N;i++)sw_plain(&mrsp,brsp);t=now()-t;
  printf(" plain switch, there and back: %.1f ns\n",t/N);
 }
 printf(" done %s\n",name);return 0;}
static void run(const char*name,DWORD64 pol2){
 char self[MAX_PATH],cmd[MAX_PATH+40];GetModuleFileNameA(0,self,MAX_PATH);sprintf(cmd,"\"%s\" %s",self,name);
 STARTUPINFOEXA si;memset(&si,0,sizeof si);si.StartupInfo.cb=sizeof si;SIZE_T n=0;
 InitializeProcThreadAttributeList(0,1,0,&n);si.lpAttributeList=malloc(n);InitializeProcThreadAttributeList(si.lpAttributeList,1,0,&n);
 DWORD64 pol[2]={0,pol2};
 if(!UpdateProcThreadAttribute(si.lpAttributeList,0,PROC_THREAD_ATTRIBUTE_MITIGATION_POLICY,pol,sizeof pol,0,0))printf("attribute: error %lu\n",GetLastError());
 PROCESS_INFORMATION pi;if(!CreateProcessA(0,cmd,0,0,TRUE,EXTENDED_STARTUPINFO_PRESENT,0,0,&si.StartupInfo,&pi)){printf("%s: start: error %lu\n",name,GetLastError());return;}
 WaitForSingleObject(pi.hProcess,60000);DWORD c=0;GetExitCodeProcess(pi.hProcess,&c);printf("exit of %s: %lx\n\n",name,c);fflush(stdout);}
int main(int c,char**v){if(c>1)return child(v[1]);
 run("off",2ull<<28);run("on",1ull<<28);run("strict",3ull<<28);return 0;}
