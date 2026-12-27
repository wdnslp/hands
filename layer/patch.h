// Entry point patching with working originals. x64 only.
#pragma once
#include <windows.h>
#include <string.h>
struct OpInfo{ int len; int rel; bool rel32; };         // rel = offset of a RIP-relative disp32 / rel32 inside the instruction, 0 = none
static OpInfo opLen(const BYTE* p){ const BYTE* s=p; bool o16=false,rexw=false; while(*p==0x66||*p==0xF2||*p==0xF3||*p==0x65||*p==0x2E){ if(*p==0x66)o16=true; p++; } if((*p&0xF0)==0x40){ rexw=(*p&8)!=0; p++; }
  BYTE op=*p++; bool modrm=false; int imm=0; bool two=false; if(op==0x0F){ two=true; op=*p++; }
  if(two){ if(op>=0x80&&op<=0x8F){ return {(int)(p-s)+4,(int)(p-s),true}; } if(op==0x1F||op==0xB6||op==0xB7||op==0xBE||op==0xBF||op==0x10||op==0x11||op==0x28||op==0x29||op==0x57||(op>=0x40&&op<=0x4F)||op==0xAF||op==0x6F||op==0x7F)modrm=true; else if(op==0xBA){modrm=true;imm=1;} else return {0,0,false}; }
  else if(op>=0x50&&op<=0x5F){} else if(op==0x90||op==0xCC||op==0xC3){}
  else if(op<0x40&&(op&7)<=3)modrm=true; else if(op<0x40&&(op&7)==4)imm=1; else if(op<0x40&&(op&7)==5)imm=o16?2:4;
  else if(op==0x63||op==0x84||op==0x85||op==0x86||op==0x87||(op>=0x88&&op<=0x8B)||op==0x8D||op==0xFF||op==0xFE||op==0xD1||op==0xD3)modrm=true;
  else if(op==0x80||op==0x83||op==0xC6||op==0xC1||op==0xC0||op==0x6B){modrm=true;imm=1;} else if(op==0x81||op==0xC7||op==0x69){modrm=true;imm=o16?2:4;}
  else if(op>=0xB8&&op<=0xBF)imm=rexw?8:(o16?2:4); else if(op>=0xB0&&op<=0xB7)imm=1; else if(op==0x6A||op==0xA8)imm=1; else if(op==0x68||op==0xA9)imm=4;
  else if(op==0xE8||op==0xE9)return {(int)(p-s)+4,(int)(p-s),true};
  else if(op==0xF6||op==0xF7){ modrm=true; if(((*p>>3)&7)<2)imm=op==0xF6?1:(o16?2:4); }
  else return {0,0,false};
  int rel=0; if(modrm){ BYTE m=*p++; int mod=m>>6,rm=m&7; if(mod!=3){ if(rm==4){ BYTE sib=*p++; if(mod==0&&(sib&7)==5)p+=4; } else if(mod==0&&rm==5){ rel=(int)(p-s); p+=4; } if(mod==1)p+=1; else if(mod==2)p+=4; } }
  p+=imm; return {(int)(p-s),rel,false}; }
struct Page{ BYTE* mod; BYTE* p; DWORD used; }; static Page g_pages[16]; static int g_np=0;
static Page* nearPage(BYTE* mod){ for(int i=0;i<g_np;i++) if(g_pages[i].mod==mod)return &g_pages[i]; SYSTEM_INFO si; GetSystemInfo(&si);
  for(INT64 d=0x100000; d<0x70000000; d+=si.dwAllocationGranularity) for(int s=-1;s<=1;s+=2){ BYTE* a=(BYTE*)((((UINT_PTR)mod)+s*d)&~(UINT_PTR)(si.dwAllocationGranularity-1)); BYTE* p=(BYTE*)VirtualAlloc(a,0x4000,MEM_COMMIT|MEM_RESERVE,PAGE_EXECUTE_READWRITE); if(p){ g_pages[g_np]={mod,p,16}; return &g_pages[g_np++]; } } return 0; }
// returns the callable original, or 0 when the function was left untouched
static void* patch(const wchar_t* mod,const char* fn,void* repl,void** orig){ HMODULE m=GetModuleHandleW(mod); if(!m)return 0; BYTE* t=(BYTE*)GetProcAddress(m,fn); if(!t)return 0;
  { MEMORY_BASIC_INFORMATION mi; VirtualQuery(t,&mi,sizeof mi); m=(HMODULE)mi.AllocationBase; }                         // forwarded exports
  Page* g=nearPage((BYTE*)m); if(!g)return 0; BYTE* o=g->p+g->used; int n=0,out=0; static const BYTE sig[4]={0x4c,0x8b,0xd1,0xb8};
  if(!memcmp(t,sig,4)){ memcpy(o,t,24); out=24; }                                                                       // plain syscall stub, position independent
  else { while(n<5){ OpInfo i=opLen(t+n); if(!i.len)return 0; memcpy(o+out,t+n,i.len); if(i.rel){ INT32 d; memcpy(&d,t+n+i.rel,4); INT64 nd=(INT64)d+(t+n)-(o+out); if(nd!=(INT32)nd)return 0; INT32 d2=(INT32)nd; memcpy(o+out+i.rel,&d2,4); } bool end=(t[n]==0xE9)||(t[n]==0xFF&&t[n+1]==0x25)||(t[n]==0x48&&t[n+1]==0xFF&&t[n+2]==0x25); n+=i.len; out+=i.len; if(end)break; }
    if(n<5)return 0; o[out]=0xFF; o[out+1]=0x25; memset(o+out+2,0,4); void* back=t+n; memcpy(o+out+6,&back,8); out+=14; }
  g->used+=(out+15)&~15; BYTE* tr=g->p+g->used; tr[0]=0xff; tr[1]=0x25; memset(tr+2,0,4); memcpy(tr+6,&repl,8); g->used+=16;
  *orig=o; DWORD pr; if(!VirtualProtect(t,8,PAGE_EXECUTE_READWRITE,&pr))return 0; INT64 rel=tr-(t+5); BYTE b[8]; memcpy(b,t,8); b[0]=0xe9; INT32 r32=(INT32)rel; memcpy(b+1,&r32,4); InterlockedExchange64((volatile LONG64*)t,*(LONG64*)b); VirtualProtect(t,8,pr,&pr); FlushInstructionCache(GetCurrentProcess(),t,8); return o; }
