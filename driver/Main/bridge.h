#pragma once
// MicUplink by XMON4U. One shared render/capture endpoint pair.
// DMA formats are both stereo PCM16 at 48 kHz.
static KSPIN_LOCK pipeLock;
static UCHAR pcm[11520]; // 60 ms, keep newest on overflow
static ULONG head, used;
static ULONGLONG lastPush;

static void ResetBridge()
{
    KIRQL old;
    KeAcquireSpinLock(&pipeLock, &old);
    head = used = 0;
    lastPush = 0;
    RtlZeroMemory(pcm, sizeof(pcm));
    KeReleaseSpinLock(&pipeLock, old);
}

static void Bridge(PUCHAR data, ULONG bytes, bool send)
{
    KIRQL old;
    KeAcquireSpinLock(&pipeLock, &old);
    const ULONGLONG now=KeQueryInterruptTime();
    if(now-lastPush>1000000) head=used=0;
    if(send) lastPush=now;
    while(bytes){
        if(!send && !used){RtlZeroMemory(data,bytes);break;}
        ULONG pos=send ? (head+used)%sizeof(pcm) : head;
        ULONG n=min(bytes,(ULONG)sizeof(pcm)-pos);
        if(send){
            RtlCopyMemory(pcm+pos,data,n);
            used+=n;
            if(used>sizeof(pcm)){
                head=(head+used-sizeof(pcm))%sizeof(pcm);
                used=sizeof(pcm);
            }
        }else{
            n=min(n,used);
            RtlCopyMemory(data,pcm+pos,n);
            head=(head+n)%sizeof(pcm);
            used-=n;
        }
        data+=n;bytes-=n;
    }
    KeReleaseSpinLock(&pipeLock,old);
}
