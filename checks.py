import numpy as np
from audiofx import LowCut,Monitor
from MicUplink import Gain
x=np.arange(48000)
for freq in [20,80,1000]:
    hp=LowCut()
    raw=np.sin(2*np.pi*freq*x/48000)
    y=np.concatenate([hp.process(b,True) for b in raw.reshape(-1,960)])
    db=20*np.log10(np.std(y[24000:])/np.std(raw[24000:]))
    print(freq,round(db,2))
    assert abs(db-{20:-24.1,80:-3.01,1000:0}[freq])<.1
data=np.array([1234,-2000]*480,dtype='<i2').tobytes()
assert Gain().apply(data,0,LowCut(),False)[0]==data
for depth in [2,4,8,12]:
    m=Monitor();m.depth=depth
    out=np.zeros((960,2))
    for _ in range(depth-1):m.queue.append(data)
    m.callback(out,960,None,None);assert not out.any()
    m.queue.append(data);m.callback(out,960,None,None);assert out.any()
print('DSP and monitor checks passed')

from tempfile import TemporaryDirectory
from pathlib import Path
from MicUplink import new_take, latest_take
import wave
with TemporaryDirectory() as folder:
    folder=Path(folder)
    old=folder/'Take-20261219.wav'
    old.write_bytes(b'legacy')
    assert latest_take(folder)==old
    for n in [1,2,3,1000]:
        if n==1000:(folder/'MicUplink Record 999.wav').touch()
        path,writer=new_take(folder)
        with writer:writer.writeframes(data)
        assert path.name==f'MicUplink Record {n:03d}.wav'
        with wave.open(str(path)) as reader:assert reader.readframes(960)==data
    assert old.read_bytes()==b'legacy'
print('Numbered recordings, legacy files and WAV readback passed')
