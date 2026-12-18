"""
Audio input: choose a device and channel, read blocks, convert to 16 kHz mono, measure the level.

Sources all offer ``rate`` and ``read()`` (a float32 mono block, or ``None`` at the end):

* ``DeviceSource`` – a sound card input (e.g. X32 into line-in, or one channel of the X-USB card)
* ``FileSource``   – an audio file, optionally played at real-time speed (test mode)
* ``ArraySource``  – a numpy array (tests)

Needs ``numpy``; ``DeviceSource`` also needs ``sounddevice``.
"""

from __future__ import annotations

import queue
import time
from dataclasses import dataclass

import numpy as np

TARGET_RATE = 16000


# --------------------------------------------------------------------------- devices

@dataclass(frozen=True)
class InputDevice:
    index: int
    name: str
    channels: int
    rate: int
    api: str
    default: bool = False

    def __str__(self) -> str:
        star = " *" if self.default else ""
        return f"[{self.index:2}] {self.name} ({self.channels} Kanäle, {self.rate} Hz, {self.api}){star}"


def list_input_devices() -> list[InputDevice]:
    """All inputs PortAudio offers. On Windows the same card appears once per driver (MME, WASAPI, …)."""
    import sounddevice as sd

    try:
        default_in = sd.default.device[0]
    except Exception:  # noqa: BLE001 – no default device
        default_in = -1
    out = []
    for i, d in enumerate(sd.query_devices()):
        if d["max_input_channels"] > 0:
            api = sd.query_hostapis(d["hostapi"])["name"]
            out.append(InputDevice(i, d["name"], int(d["max_input_channels"]), int(d["default_samplerate"]), api,
                                   i == default_in))
    return out


# --------------------------------------------------------------------------- level

@dataclass(frozen=True)
class Level:
    peak: float      # 0..1
    rms_db: float    # dBFS, -100 for silence
    clipping: bool

    @property
    def peak_db(self) -> float:
        return 20 * np.log10(self.peak) if self.peak > 0 else -100.0


def measure(block: np.ndarray) -> Level:
    if block.size == 0:
        return Level(0.0, -100.0, False)
    peak = float(np.max(np.abs(block)))
    rms = float(np.sqrt(np.mean(np.square(block, dtype=np.float64))))
    return Level(peak, 20 * np.log10(rms) if rms > 1e-10 else -100.0, peak >= 0.99)


def pick_channel(block: np.ndarray, channel: int) -> np.ndarray:
    """``channel`` 0 = mix all channels, 1 = first (left), 2 = second (right), …"""
    if block.ndim == 1:
        return block
    if channel <= 0:
        return block.mean(axis=1)
    if channel > block.shape[1]:
        raise ValueError(f"Kanal {channel} gibt es nicht – das Gerät hat {block.shape[1]} Kanäle.")
    return block[:, channel - 1]


# --------------------------------------------------------------------------- resampling

class Resampler:
    """Streaming sample-rate conversion to 16 kHz: windowed-sinc low-pass, then linear interpolation."""

    def __init__(self, src_rate: int, dst_rate: int = TARGET_RATE, taps: int = 63):
        self.src, self.dst = int(src_rate), int(dst_rate)
        self._step = self.src / self.dst
        self._pos = 0.0
        self._tail = np.zeros(0, dtype=np.float32)
        if self.src > self.dst:
            cutoff = 0.45 * self.dst / self.src          # relative to src rate, a bit below Nyquist of dst
            n = np.arange(taps) - (taps - 1) / 2
            h = np.sinc(2 * cutoff * n) * np.hamming(taps)
            self._fir = (h / h.sum()).astype(np.float32)
            self._hist = np.zeros(taps - 1, dtype=np.float32)
        else:
            self._fir = None

    def process(self, x: np.ndarray) -> np.ndarray:
        x = np.asarray(x, dtype=np.float32)
        if self.src == self.dst:
            return x
        if self._fir is not None:
            padded = np.concatenate([self._hist, x])
            x = np.convolve(padded, self._fir, mode="valid").astype(np.float32)
            self._hist = padded[-(len(self._fir) - 1):]
        buf = np.concatenate([self._tail, x])
        if len(buf) < 2:
            self._tail = buf
            return np.zeros(0, dtype=np.float32)
        last = len(buf) - 1
        n_out = int(np.floor((last - self._pos) / self._step)) + 1 if last >= self._pos else 0
        positions = self._pos + np.arange(n_out) * self._step
        out = np.interp(positions, np.arange(len(buf)), buf).astype(np.float32)
        nxt = self._pos + n_out * self._step
        keep = min(int(np.floor(nxt)), len(buf))   # the next position may lie beyond this block
        self._tail = buf[keep:]
        self._pos = nxt - keep
        return out


# --------------------------------------------------------------------------- sources

class ArraySource:
    """Mono float32 array as a source (tests)."""

    def __init__(self, audio: np.ndarray, rate: int = TARGET_RATE, block_seconds: float = 0.1,
                 realtime: bool = False):
        self.audio = np.asarray(audio, dtype=np.float32)
        self.rate = rate
        self.block = max(1, int(rate * block_seconds))
        self.realtime = realtime
        self._pos = 0
        self._started = None

    def read(self) -> np.ndarray | None:
        if self._pos >= len(self.audio):
            return None
        if self.realtime:
            if self._started is None:
                self._started = time.monotonic()
            wait = self._started + self._pos / self.rate - time.monotonic()
            if wait > 0:
                time.sleep(wait)
        block = self.audio[self._pos:self._pos + self.block]
        self._pos += self.block
        return block

    def close(self) -> None:
        self._pos = len(self.audio)


class FileSource(ArraySource):
    """Audio file (mp3, wav, m4a, …) – test mode. ``realtime=True`` plays it at normal speed like a live sermon."""

    def __init__(self, path: str, realtime: bool = True, block_seconds: float = 0.1):
        from faster_whisper.audio import decode_audio

        super().__init__(decode_audio(str(path), sampling_rate=TARGET_RATE), TARGET_RATE, block_seconds, realtime)


class DeviceSource:
    """Live input from a sound card. ``channel`` 0 = mix, 1 = left/first, 2 = right/second, …"""

    def __init__(self, device: int | None = None, channel: int = 0, block_seconds: float = 0.1):
        import sounddevice as sd

        info = sd.query_devices(device, "input")
        self.name = info["name"]
        self.rate = int(info["default_samplerate"])
        channels = int(info["max_input_channels"])
        if channel > channels:
            raise ValueError(f"Kanal {channel} gibt es nicht – „{self.name}“ hat {channels} Kanäle.")
        self.channel = channel
        self.overflows = 0
        self._q: queue.Queue = queue.Queue(maxsize=200)
        self._closed = False

        def callback(indata, _frames, _time, status):
            if status.input_overflow:
                self.overflows += 1
            try:
                self._q.put_nowait(pick_channel(indata, channel).astype(np.float32, copy=True))
            except queue.Full:
                self.overflows += 1

        self._stream = sd.InputStream(device=device, channels=channels if channel else min(channels, 2),
                                      samplerate=self.rate, blocksize=int(self.rate * block_seconds),
                                      dtype="float32", callback=callback)
        self._stream.start()

    def read(self) -> np.ndarray | None:
        while not self._closed:
            try:
                return self._q.get(timeout=0.5)
            except queue.Empty:
                continue
        return None

    def close(self) -> None:
        self._closed = True
        self._stream.stop()
        self._stream.close()
