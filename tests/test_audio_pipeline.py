"""Audio, segmentation and pipeline tests – synthetic audio, no speech model needed."""

import pytest

np = pytest.importorskip("numpy")

from bibleref.audio import ArraySource, Resampler, measure, pick_channel  # noqa: E402
from bibleref.pipeline import Callbacks, Pipeline  # noqa: E402
from bibleref.speech import HALLUCINATIONS, Segmenter, Transcript, energy_vad  # noqa: E402

RATE = 16000
rng = np.random.default_rng(1)


def silence(sec, level=0.001):
    return (rng.standard_normal(int(sec * RATE)) * level).astype(np.float32)


def speech(sec, level=0.1):
    """Noise with a 4 Hz syllable rhythm – loud enough to count as speech for the energy VAD."""
    t = np.arange(int(sec * RATE)) / RATE
    env = 0.6 + 0.4 * np.sin(2 * np.pi * 4 * t)
    return (rng.standard_normal(len(t)) * level * env).astype(np.float32)


def make(*parts):
    """make(("s", 2.0), ("p", 1.0), …): s = speech, p = pause."""
    return np.concatenate([speech(d) if k == "s" else silence(d) for k, d in parts])


# --------------------------------------------------------------------------- audio helpers

def test_measure_levels():
    assert measure(np.zeros(100, dtype=np.float32)).rms_db == -100.0
    full = measure(np.ones(100, dtype=np.float32))
    assert full.clipping and abs(full.rms_db) < 0.01
    half = measure(np.full(100, 0.5, dtype=np.float32))
    assert not half.clipping and -6.1 < half.rms_db < -5.9


def test_pick_channel():
    stereo = np.array([[1.0, 3.0], [2.0, 4.0]], dtype=np.float32)
    assert pick_channel(stereo, 1).tolist() == [1.0, 2.0]
    assert pick_channel(stereo, 2).tolist() == [3.0, 4.0]
    assert pick_channel(stereo, 0).tolist() == [2.0, 3.0]
    with pytest.raises(ValueError):
        pick_channel(stereo, 3)


@pytest.mark.parametrize("src", [44100, 48000, 96000, 22050, 8000, 16000])
def test_resampler_length_and_tone(src):
    """1 s of a 440 Hz tone in odd-sized blocks → ~16000 samples, tone preserved."""
    t = np.arange(src) / src
    tone = np.sin(2 * np.pi * 440 * t).astype(np.float32)
    r = Resampler(src)
    out = np.concatenate([r.process(tone[i:i + 1234]) for i in range(0, len(tone), 1234)])
    assert abs(len(out) - RATE) <= 2          # no drift: timestamps must stay right for a whole sermon
    spectrum = np.abs(np.fft.rfft(out[1000:15000]))
    peak_hz = np.argmax(spectrum) * RATE / len(out[1000:15000])
    assert abs(peak_hz - 440) < 5


def test_resampler_no_drift_over_an_hour():
    r = Resampler(44100)
    total = sum(len(r.process(np.zeros(4410, dtype=np.float32))) for _ in range(36000))   # 1 h in 0.1 s blocks
    assert abs(total - 3600 * RATE) <= 2


def test_resampler_removes_frequencies_above_8khz():
    """A 12 kHz tone at 48 kHz must not fold back into the speech band (aliasing)."""
    src = 48000
    t = np.arange(src) / src
    tone = np.sin(2 * np.pi * 12000 * t).astype(np.float32)
    out = Resampler(src).process(tone)
    assert np.sqrt(np.mean(out[200:] ** 2)) < 0.05


# --------------------------------------------------------------------------- VAD / segmenter

def test_energy_vad_finds_speech():
    audio = make(("p", 1), ("s", 2), ("p", 1), ("s", 1), ("p", 1))
    regions = energy_vad(audio)
    assert len(regions) == 2
    assert abs(regions[0][0] / RATE - 1.0) < 0.1 and abs(regions[0][1] / RATE - 3.0) < 0.1
    assert abs(regions[1][0] / RATE - 4.0) < 0.1


def test_energy_vad_only_speech_and_only_silence():
    assert energy_vad(silence(3)) == []
    regions = energy_vad(speech(3))
    assert len(regions) == 1 and regions[0][1] - regions[0][0] > 2.8 * RATE


def feed_all(seg, audio, block=1600):
    out = []
    for i in range(0, len(audio), block):
        out += seg.feed(audio[i:i + block])
    return out + seg.flush()


def test_segmenter_cuts_at_pauses():
    audio = make(("p", 0.5), ("s", 2), ("p", 1), ("s", 3), ("p", 1), ("s", 1.5), ("p", 0.3))
    utts = feed_all(Segmenter(energy_vad), audio)
    assert len(utts) == 3
    # speech starts at 0.5, 3.5 and 7.5 s; utterances include 0.2 s padding
    assert [round(u.start, 1) for u in utts] == pytest.approx([0.3, 3.3, 7.3], abs=0.1)
    assert all(u.audio.dtype == np.float32 for u in utts)
    durations = [u.duration for u in utts]
    assert abs(durations[0] - 2.4) < 0.3 and abs(durations[1] - 3.4) < 0.3


def test_short_pause_does_not_cut():
    audio = make(("p", 0.5), ("s", 2), ("p", 0.3), ("s", 2), ("p", 1))
    utts = feed_all(Segmenter(energy_vad, silence_seconds=0.7), audio)
    assert len(utts) == 1 and utts[0].duration > 4


def test_long_speech_is_cut_at_max_length():
    audio = make(("p", 0.5), *[("s", 3), ("p", 0.3)] * 10, ("p", 1))   # 33 s without a long pause
    utts = feed_all(Segmenter(energy_vad, max_seconds=15), audio)
    assert len(utts) >= 3
    assert all(u.duration <= 15.5 for u in utts)
    covered = sum(u.duration for u in utts)
    assert covered > 30


def test_silence_produces_nothing_and_buffer_stays_small():
    seg = Segmenter(energy_vad)
    for _ in range(600):                                   # 60 s of silence
        assert seg.feed(silence(0.1)) == []
    assert len(seg._buf) < RATE                            # memory does not grow


def test_utterance_times_are_stream_times():
    audio = make(("p", 30), ("s", 2), ("p", 1))
    utts = feed_all(Segmenter(energy_vad), audio)
    assert len(utts) == 1 and 29.5 < utts[0].start < 30.1


# --------------------------------------------------------------------------- hallucination filter

def test_hallucination_patterns():
    import re
    rx = re.compile("|".join(HALLUCINATIONS), re.IGNORECASE)
    assert rx.search("Untertitel im Auftrag des ZDF, 2020")
    assert rx.search("Vielen Dank fürs Zuschauen!")
    assert rx.search("[Musik]")
    assert not rx.search("Wir lesen Johannes 3, Vers 16.")
    assert not rx.search("Die Musik in der Bibel ist ein schönes Thema.")


# --------------------------------------------------------------------------- pipeline

class FakeTranscriber:
    """Returns a prepared sentence per utterance instead of running Whisper."""

    def __init__(self, sentences):
        self.sentences = list(sentences)
        self.calls = 0

    def transcribe(self, u):
        text = self.sentences[self.calls] if self.calls < len(self.sentences) else ""
        self.calls += 1
        return Transcript(text, u.start, u.end, 0.01)


def run_pipeline(audio, sentences, rate=RATE, **kw):
    got = {"t": [], "d": [], "w": [], "levels": 0, "done": False}
    cb = Callbacks(transcript=lambda t: got["t"].append(t.text), detection=lambda d: got["d"].append(d),
                   warning=lambda w: got["w"].append(w),
                   level=lambda lvl: got.__setitem__("levels", got["levels"] + 1),
                   finished=lambda: got.__setitem__("done", True))
    pipe = Pipeline(ArraySource(audio, rate), FakeTranscriber(sentences), Segmenter(energy_vad),
                    callbacks=cb, **kw)
    pipe.run()
    return got, pipe


def test_pipeline_end_to_end_with_fake_whisper():
    audio = make(("p", 0.5), ("s", 2), ("p", 1), ("s", 2), ("p", 1), ("s", 2), ("p", 1))
    got, pipe = run_pipeline(audio, ["Wir lesen heute Johannes 3.", "Und in Vers 16 heißt es,",
                                     "denn also hat Gott die Welt geliebt."])
    assert got["done"]
    assert got["t"] == ["Wir lesen heute Johannes 3.", "Und in Vers 16 heißt es,",
                        "denn also hat Gott die Welt geliebt."]
    assert [d.reference.display() for d in got["d"]] == ["Joh 3", "Joh 3,16"]
    assert pipe.stats.utterances == 3
    assert got["w"] == []


def test_pipeline_resamples_48k_input():
    audio16 = make(("p", 0.5), ("s", 2), ("p", 1))
    audio48 = np.repeat(audio16, 3)                         # crude 48 kHz version
    got, _ = run_pipeline(audio48, ["Römer 8, Vers 28"], rate=48000)
    assert [d.reference.display() for d in got["d"]] == ["Röm 8,28"]


def test_pipeline_empty_text_is_ignored():
    audio = make(("p", 0.5), ("s", 1), ("p", 1))
    got, pipe = run_pipeline(audio, [""])
    assert got["t"] == [] and pipe.stats.utterances == 1


def test_pipeline_reports_transcriber_errors():
    class Broken:
        def transcribe(self, u):
            raise RuntimeError("Modell kaputt")

    got = []
    pipe = Pipeline(ArraySource(make(("p", 0.5), ("s", 1), ("p", 1))), Broken(), Segmenter(energy_vad),
                    callbacks=Callbacks(warning=got.append))
    pipe.run()
    assert got and "Modell kaputt" in got[0]


def test_short_sentence_pauses_cut_long_speech_early():
    """A preacher who hardly pauses: after 5 s a 0.4 s sentence pause is enough – keeps the delay low."""
    audio = make(("p", 0.5), ("s", 3), ("p", 0.4), ("s", 3), ("p", 0.4), ("s", 3), ("p", 0.4), ("s", 3), ("p", 1))
    seg = Segmenter(energy_vad)
    emitted_at = []
    pos = 0
    for i in range(0, len(audio), 1600):
        pos += len(audio[i:i + 1600])
        for u in seg.feed(audio[i:i + 1600]):
            emitted_at.append((pos / RATE, u))
    assert len(emitted_at) >= 2
    first_time, first = emitted_at[0]
    assert first.duration < 8                     # cut at the sentence pause, not at the 12 s hard limit
    assert first_time < 6.5                       # handed over once 5 s are reached, not after 12 s
