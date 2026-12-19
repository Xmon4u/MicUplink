
#include <cassert>
#include <cstring>
#include <algorithm>
using std::min;
using ULONG=unsigned long;using UCHAR=unsigned char;using PUCHAR=UCHAR*;using ULONGLONG=unsigned long long;using KSPIN_LOCK=int;using KIRQL=int;
#define KeAcquireSpinLock(a,b)
#define KeReleaseSpinLock(a,b)
#define RtlCopyMemory memcpy
#define RtlZeroMemory(a,b) memset(a,0,b)
ULONGLONG clockTick=0;
ULONGLONG KeQueryInterruptTime(){return clockTick;}
#include "driver/Main/bridge.h"
#include <deque>
#include <random>
int main(){
 UCHAR a[19200],b[19200];
 for(int i=0;i<19200;i++)a[i]=i%251;
 Bridge(a,3840,true);Bridge(b,3840,false);assert(!memcmp(a,b,3840));
 Bridge(a,19200,true);Bridge(b,19200,false);assert(!memcmp(a+7680,b,11520));
 for(int i=11520;i<19200;i++)assert(!b[i]);
 Bridge(a,3840,true);clockTick+=2000000;Bridge(b,3840,false);
 for(int i=0;i<3840;i++)assert(!b[i]);

 std::mt19937 rng(100);
 std::deque<UCHAR> ref;
 for(int i=0;i<20000;i++){
   if(i%137==0){ ResetBridge(); ref.clear(); }
   const ULONG n=4*(1+rng()%1200);
   clockTick+=1000;
   if(rng()%2){
      for(ULONG j=0;j<n;j++){a[j]=UCHAR(rng());ref.push_back(a[j]);}
      while(ref.size()>sizeof(pcm))ref.pop_front();
      Bridge(a,n,true);
   }else{
      Bridge(b,n,false);
      for(ULONG j=0;j<n;j++){
         if(ref.empty())assert(!b[j]);
         else{assert(ref.front()==b[j]);ref.pop_front();}
      }
   }
   assert(used==ref.size());
 }
}
