"""Sunete de tastare generate din cod, fără fișiere audio."""
import array
import math
import os
import random

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
try:
    from pygame import mixer
except ImportError:
    mixer = None  # aplicația merge și fără pygame, doar că fără sunet

SAMPLE_RATE = 44100
VOLUME = 0.5  # între 0 și 1
STYLE = "mecanic"  # "mecanic", "clicky" sau "laptop"

# Cum vibrează tasta în fiecare stil: (frecvență în Hz, durată în ms, intensitate)
STYLES = {
    "mecanic": [(190, 7, 0.4), (430, 5, 0.8), (1150, 3, 0.9), (2700, 1.5, 0.8)],
    "clicky": [(320, 5, 0.5), (1900, 3, 0.7), (3700, 2.5, 1.0), (6100, 1.5, 0.5)],
    "laptop": [(260, 4, 0.7), (900, 2.5, 0.7), (2300, 1.5, 0.5), (4500, 1, 0.2)],
}


def make_hit(modes, pitch):
    """O lovitură: un zgomot foarte scurt care pune în vibrație corpul tastei."""
    total = int(SAMPLE_RATE * 0.06)
    burst = [
        random.uniform(-1, 1) * math.exp(-n / (SAMPLE_RATE * 0.001))
        for n in range(total)
    ]
    hit = [0.0] * total
    for frequency, decay_ms, gain in modes:
        # Rezonator: păstrează din zgomot doar zona din jurul frecvenței.
        r = math.exp(-1000 / (decay_ms * SAMPLE_RATE))
        c = 2 * r * math.cos(2 * math.pi * frequency * pitch / SAMPLE_RATE)
        y1 = y2 = 0.0
        output = []
        for x in burst:
            y1, y2 = x + c * y1 - r * r * y2, y1
            output.append(y1)
        peak = max(map(abs, output))
        hit = [h + gain * y / peak for h, y in zip(hit, output)]
    peak = max(map(abs, hit))
    return [h / peak for h in hit]


def make_key(modes, pitch):
    """O apăsare întreagă: atingere, lovitura de la capăt și ridicarea tastei."""
    pitch *= random.uniform(0.94, 1.06)
    release = random.uniform(0.07, 0.09)
    parts = ((0, 0.25, 1.3), (0.007, 1.0, 1.0), (release, 0.18, 1.4))
    mix = [0.0] * int(SAMPLE_RATE * 0.16)
    for start, loudness, brightness in parts:
        offset = int(start * SAMPLE_RATE)
        for n, value in enumerate(make_hit(modes, pitch * brightness)):
            mix[offset + n] += loudness * value
    peak = max(map(abs, mix))
    return array.array("h", (int(29000 * v / peak) for v in mix)).tobytes()


class TypingSounds:
    def __init__(self):
        self.enabled = True
        self.sounds = {}
        if mixer is None:
            return
        try:
            # Buffer mic, ca sunetul să se audă imediat după apăsare.
            mixer.init(SAMPLE_RATE, -16, 1, buffer=256, allowedchanges=0)
        except Exception:  # de exemplu, nu există placă de sunet
            return
        mixer.set_num_channels(16)
        modes = STYLES[STYLE]
        clicks = {
            "key": [make_key(modes, 1.0) for _ in range(8)],
            "space": [make_key(modes, 0.7) for _ in range(3)],
            # Doar vibrațiile joase: greșeala sună înfundat.
            "wrong": [make_key(modes[:2], 0.6) for _ in range(3)],
        }
        for kind, variants in clicks.items():
            self.sounds[kind] = [mixer.Sound(buffer=data) for data in variants]
            for sound in self.sounds[kind]:
                sound.set_volume(VOLUME)

    @property
    def available(self):
        return bool(self.sounds)

    def play(self, kind):
        if self.enabled and self.available:
            random.choice(self.sounds[kind]).play()
