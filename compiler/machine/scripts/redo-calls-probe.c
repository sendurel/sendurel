// A block's stack run twice, with the shadow stack on:
// the bytes are put back, and each open call is done
// again by a real call, so its `ret` agrees.
//   x86_64-w64-mingw32-gcc -O2 -o redo.exe redo-calls-probe.c
#define _WIN32_WINNT 0x0A00
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
typedef unsigned long long u64;
u64 rdssp(void){u64 x=0;__asm__ volatile("rdsspq %0":"+r"(x));return x;}
static double now(void){LARGE_INTEGER f,c;QueryPerformanceFrequency(&f);QueryPerformanceCounter(&c);return (double)c.QuadPart*1e9/f.QuadPart;}
static void *mainf; static volatile u64 fssp;
static VOID CALLBACK holder(void*p){fssp=rdssp();for(;;)SwitchToFiber(mainf);}
static u64 scan(u64 s){for(int i=1;i<200;i++){u64 a=s-8*i;if(*(volatile u64*)a==((a+8)|1))return a;}return 0;}
u64 msp,mtok,csp,ctok,topp; int depthn;
// go_first: main to the block's first run; go(v): main to
// the waiting block with value v; redo(list,n,v): the same,
// doing the n calls again; yield: block to main
__asm__(
".globl go_first\ngo_first:\n push %rbp\n push %rbx\n push %rsi\n push %rdi\n mov %rsp,msp(%rip)\n mov %rcx,%rbx\n"
" xor %eax,%eax\n rdsspq %rax\n test %rax,%rax\n je 1f\n sub $8,%rax\n mov %rax,mtok(%rip)\n mov ctok(%rip),%r9\n rstorssp (%r9)\n saveprevssp\n1: mov %rbx,%rsp\n"
" mov depthn(%rip),%ecx\n call deep\n mov %rax,%rbx\n"
".globl back\nback: xor %eax,%eax\n rdsspq %rax\n test %rax,%rax\n je 2f\n sub $8,%rax\n mov %rax,ctok(%rip)\n mov mtok(%rip),%r9\n rstorssp (%r9)\n saveprevssp\n2: mov msp(%rip),%rsp\n mov %rbx,%rax\n pop %rdi\n pop %rsi\n pop %rbx\n pop %rbp\n ret\n"
".globl deep\ndeep: push %rbp\n mov %rsp,%rbp\n sub $32,%rsp\n mov %rcx,-8(%rbp)\n test %ecx,%ecx\n je 3f\n dec %ecx\n call deep\n add -8(%rbp),%rax\n leave\n ret\n3: call yield\n leave\n ret\n"
".globl yield\nyield: push %rbp\n mov %rsp,csp(%rip)\n mov $-1,%rbx\n jmp back\n"
".globl go\ngo:\n push %rbp\n push %rbx\n push %rsi\n push %rdi\n mov %rsp,msp(%rip)\n mov %rcx,%rbx\n"
" xor %eax,%eax\n rdsspq %rax\n test %rax,%rax\n je 1f\n sub $8,%rax\n mov %rax,mtok(%rip)\n mov ctok(%rip),%r9\n rstorssp (%r9)\n saveprevssp\n1: mov csp(%rip),%rsp\n mov %rbx,%rax\n pop %rbp\n ret\n"
".globl redo\nredo:\n push %rbp\n push %rbx\n push %rsi\n push %rdi\n mov %rsp,msp(%rip)\n mov %r8,%rbx\n mov %rcx,%rsi\n mov %rdx,%rdi\n"
" xor %eax,%eax\n rdsspq %rax\n test %rax,%rax\n je 1f\n sub $8,%rax\n mov %rax,mtok(%rip)\n mov ctok(%rip),%r9\n rstorssp (%r9)\n saveprevssp\n"
"1: test %rdi,%rdi\n je 5f\n mov (%rsi),%rsp\n add $8,%rsp\n call 4f\n"
// a frame returns here: on at its own address
".globl again\nagain: mov topp(%rip),%r10\n mov 8(%r10),%r11\n sub $16,%r10\n mov %r10,topp(%rip)\n jmp *%r11\n"
"4: mov %rsi,topp(%rip)\n add $16,%rsi\n dec %rdi\n jmp 1b\n"
"5: mov csp(%rip),%rsp\n mov %rbx,%rax\n pop %rbp\n ret\n");
long long go_first(u64),go(u64),redo(u64*,u64,u64);
static int child(const char*name){
 setvbuf(stdout,0,_IONBF,0);
 u64 s=rdssp();printf("== %s: ssp %llx\n",name,s);
 mainf=ConvertThreadToFiber(0);
 int ds[]={5,100,2000};
 for(int k=0;k<3;k++){
  void*h=CreateFiberEx(4096,1<<20,0,holder,0);SwitchToFiber(h);
  if(s){ctok=scan(fssp);if(!ctok){printf("no token\n");return 3;}}
  size_t size=1<<20;char*st=VirtualAlloc(0,size,MEM_COMMIT|MEM_RESERVE,PAGE_READWRITE);u64 top=(u64)st+size-64;
  depthn=ds[k];long long want=(long long)depthn*(depthn+1)/2;
  long long a=go_first(top);
  // the snapshot: the live bytes, and the slot of each open
  // return address, outermost first
  u64 low=csp,n=top-low;char*snap=malloc(n);memcpy(snap,(void*)low,n);u64 csp0=csp;
  int nf=0;u64*l=malloc(16*(depthn+4));
  {u64 fp=*(u64*)csp;u64 slot=csp+8;u64 tmp[2*2100];int m=0;
   for(;;){tmp[2*m]=slot;tmp[2*m+1]=*(u64*)slot;m++;if(m==depthn+2)break;slot=fp+8;fp=*(u64*)fp;}
   nf=m;for(int i=0;i<m;i++){l[2*i]=tmp[2*(m-1-i)];l[2*i+1]=tmp[2*(m-1-i)+1];}}
  long long b=go(7);
  int ok=(a==-1)&&(b==want+7);
  int R=k==2?2000:20000;double t=now();
  for(int i=0;i<R;i++){memcpy((void*)low,snap,n);csp=csp0;long long c=redo(l,nf,i);if(c!=want+i){printf("  wrong %lld at %d\n",c,i);ok=0;break;}}
  t=now()-t;
  printf(" depth %d: %s, %.0f ns each run, %.2f ns a frame\n",ds[k],ok?"right":"WRONG",t/R,t/R/nf);
  if(!s){t=now();for(int i=0;i<R;i++){memcpy((void*)low,snap,n);csp=csp0;go(i);}t=now()-t;printf("   with no calls again: %.2f ns a frame\n",t/R/nf);}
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
