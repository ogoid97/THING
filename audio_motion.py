import threading
import numpy as np
import soundcard as sc
from music import Spectrum

class SystemAudio:
    def __init__(self):
        self.spectrum=Spectrum()
        self.level=0.0
        self.running=False
        self.thread=None
        self.error=''
        self.available=False

    def start(self):
        if self.running:return
        self.running=True
        self.thread=threading.Thread(target=self._capture,daemon=True)
        self.thread.start()

    def stop(self):
        self.running=False
        if self.thread and self.thread.is_alive():self.thread.join(timeout=1)
        self.level=0.0
        self.spectrum.clear()

    def _capture(self):
        try:
            speaker=sc.default_speaker()
            if speaker is None:raise RuntimeError('No default speaker found')
            loopback=sc.get_microphone(id=str(speaker.id),include_loopback=True)
            if loopback is None:raise RuntimeError('No system audio loopback available')
            self.available=True
            with loopback.recorder(samplerate=48000,blocksize=2048) as recorder:
                while self.running:
                    data=recorder.record(numframes=2048)
                    if data is None or not data.size:continue
                    self.spectrum.update(data,48000)
                    rms=float(np.sqrt(np.mean(np.square(data.astype(np.float64)))))
                    target=min(1.0,rms*5.0)
                    factor=.48 if target>self.level else .14
                    self.level+=(target-self.level)*factor
        except Exception as e:
            self.error=str(e)
            self.available=False
        finally:
            self.running=False
            self.level=0.0