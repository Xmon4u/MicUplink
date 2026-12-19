"""Opt-in live acceptance check. Only opens MicUplink endpoints. No files recorded."""
import numpy as np
import sounddevice as sd
import sys

def endpoint(direction):
    matches = [d for d in sd.query_devices()
               if sd.query_hostapis(d['hostapi'])['name']=='Windows WASAPI'
               and 'micuplink' in d['name'].lower() and d['max_'+direction+'_channels']>=2]
    if len(matches)!=1:
        sys.exit(f'Cannot test: expected one MicUplink {direction} device, found {len(matches)}.')
    return matches[0]['index']

source, sink=endpoint('input'), endpoint('output')
t=np.arange(48000)/48000
signal=(.08*np.sin(2*np.pi*997*t)).astype('float32')
settings=dict(samplerate=48000, channels=2, dtype='float32',
              extra_settings=sd.WasapiSettings(auto_convert=True))
with sd.InputStream(device=source,**settings) as mic, sd.OutputStream(device=sink,**settings) as feed:
    received=[]
    both=np.column_stack([signal,signal])
    for chunk in np.split(np.vstack([both,both*0]),100):
        feed.write(chunk)
        received.append(mic.read(960)[0])
y=np.concatenate(received)
for i in (0,1):
    segment=y[12000:36000,i]
    freq=np.argmax(abs(np.fft.rfft(segment)))*2
    if abs(freq-997)>3 or np.std(segment)<.005 or np.std(y[-12000:,i])>.001:
        sys.exit(f'Channel {i+1} failed the test signal or silence check.')
print('MicUplink WASAPI render to capture passed on both channels.')
