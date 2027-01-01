"""Analyse the loaded local file. System loopback lives in audio_motion.py."""
import wave
from pathlib import Path
import numpy as np

BANDS = ('level', 'bass', 'mid', 'treble')


class Spectrum:
    """Summarise the latest 2048 samples using one vectorised FFT."""
    def __init__(self):
        self.window = np.hanning(2048)
        self.clear()

    def clear(self):
        self.levels = dict.fromkeys(BANDS, 0.0)
        self.bars = np.zeros(32)
        self.wave = np.zeros(128)

    def update(self, samples, rate):
        block = np.zeros(2048)
        samples = np.asarray(samples, dtype=float)[-2048:]
        if samples.ndim == 2:
            samples = samples.mean(axis=1)
        block[:len(samples)] = samples
        amplitudes = np.abs(np.fft.rfft(block * self.window)) / 512
        hz = np.fft.rfftfreq(len(block), 1 / rate)
        indices = np.searchsorted(hz, np.geomspace(20, min(16000, rate/2), 33))
        # Logarithmic display response with a short decay.
        peaks = np.maximum.reduceat(amplitudes, np.minimum(indices, 1024))[:-1]
        self.bars = np.maximum(self.bars*.72, np.log1p(40*peaks)/np.log(41))
        self.wave = block[::16]
        values = [np.sqrt(np.mean(block**2))*2.5]
        for lo,hi in [(20,220),(220,2400),(2400,20000)]:
            band=amplitudes[(hz>=lo)&(hz<hi)]
            values.append(float(np.sqrt(np.mean(band**2))*12) if band.size else 0)
        for band, level in zip(BANDS, values):
            self.levels[band] = max(self.levels[band]*.72, min(1., float(level)))


class PCM:
    """Read ordinary 16-bit WAV files without loading an entire track into memory."""
    def __init__(self, path):
        self.stream = wave.open(str(path), 'rb')
        if self.stream.getsampwidth() != 2:
            self.close()
            raise ValueError('Use the general decoder for this WAV.')
        self.samplerate = self.stream.getframerate()

    def __len__(self):
        return self.stream.getnframes()

    def seek(self, frame):
        self.stream.setpos(frame)

    def read(self, count):
        raw = self.stream.readframes(count)
        samples = np.frombuffer(raw, '<i2').astype('float32') / 32768
        return samples.reshape(-1, self.stream.getnchannels())

    def close(self):
        self.stream.close()


def open_track(path):
    if Path(path).suffix.lower() == '.wav':
        try:
            return PCM(path)
        except (ValueError, wave.Error):
            pass
    import soundfile
    return soundfile.SoundFile(str(path))


class Player:
    def __init__(self):
        self.spectrum = Spectrum()
        self.path = None
        self.reader = None
        self.playing = False
        self.paused = False
        self.volume = 55
        self.position = 0

    def load(self, path):
        from pygame import mixer
        self.stop()
        if not mixer.get_init():
            mixer.init(buffer=512)
        reader = open_track(path)
        try:
            mixer.music.load(str(path))
        except Exception:
            reader.close()
            raise
        if self.reader:
            self.reader.close()
        self.reader = reader
        self.path = Path(path)
        self.toggle()

    def toggle(self):
        if not self.path:
            return
        from pygame import mixer
        if self.playing:
            mixer.music.pause()
            self.playing, self.paused = False, True
            self.spectrum.clear()
            return
        if self.paused:
            mixer.music.unpause()
        else:
            mixer.music.play()
        self.playing, self.paused = True, False

    def stop(self):
        if self.path:
            from pygame import mixer
            mixer.music.stop()
        self.playing = self.paused = False
        self.spectrum.clear()
        self.position = 0

    def tick(self):
        if not self.playing:
            return
        from pygame import mixer
        mixer.music.set_volume(self.volume / 100)
        self.position = mixer.music.get_pos()
        if self.position < 0 or not mixer.music.get_busy():
            self.stop()
            return
        rate = self.reader.samplerate
        start = min(len(self.reader), int(self.position*rate/1000))
        self.reader.seek(start)
        self.spectrum.update(self.reader.read(2048), rate)
