"""Optional local processing. The monitor never owns the recording clock."""
import math
from collections import deque
import numpy as np

class LowCut:
    """80 Hz Butterworth biquad. Maintain state across 20 ms network frames."""
    def __init__(self):
        k = math.tan(math.pi * 80 / 48000)
        norm = 1 / (1 + math.sqrt(2)*k + k*k)
        self.b = norm
        self.a1 = 2*(k*k-1)*norm
        self.a2 = (1-math.sqrt(2)*k+k*k)*norm
        self.z1 = self.z2 = 0.
        self.wet = 0.

    def process(self, x, enabled):
        b, a1, a2 = self.b, self.a1, self.a2
        z1, z2 = self.z1, self.z2
        result = []
        for sample in x.tolist():
            bx = b*sample
            y = bx + z1
            z1 = z2 - 2*bx - a1*y
            z2 = bx - a2*y
            result.append(y)
        self.z1, self.z2 = z1, z2
        target = float(enabled)
        if self.wet != target:
            mix = np.linspace(self.wet, target, len(x), dtype=np.float32)
            self.wet = target
            return x + mix*(np.asarray(result,dtype=np.float32)-x)
        return np.asarray(result,dtype=np.float32) if enabled else x

def outputs():
    import sounddevice as sd
    return {d['name']:d['index'] for d in sd.query_devices()
            if d['max_output_channels'] >= 2 and
            sd.query_hostapis(d['hostapi'])['name']=='Windows WASAPI'}

class Monitor:
    def __init__(self):
        self.stream = None
        self.queue = deque(maxlen=12)
        self.depth = 4
        self.primed = False
        self.level = .15

    def callback(self, out, frames, timing, status):
        out.fill(0)
        if not self.primed and len(self.queue) < self.depth:
            return
        try:
            data = self.queue.popleft()
        except IndexError:
            self.primed = False
            return
        self.primed = True
        out[:] = np.frombuffer(data, dtype='<i2')[:,None] * (self.level/32768.)

    def push(self, block):
        if self.stream is not None:
            self.queue.append(block)

    def close(self):
        stream,self.stream=self.stream,None
        if stream is not None:
            stream.abort()
            stream.close()
        self.queue.clear()
        self.primed=False

    def start(self, device, delay, volume):
        import sounddevice as sd
        self.close()
        self.level = volume/100
        self.depth = delay//20
        self.queue = deque(maxlen=self.depth+6)
        stream = sd.OutputStream(device=device, channels=2, dtype='float32',
             samplerate=48000,blocksize=960,latency='low',callback=self.callback,
             extra_settings=sd.WasapiSettings(auto_convert=True))
        try:
            stream.start()
        except Exception:
            stream.close()
            raise
        self.stream=stream
