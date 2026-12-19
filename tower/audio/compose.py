"""Rebuild the original PCM score with NumPy (only needed for composition)."""
from pathlib import Path
import wave
import numpy as np

RATE = 22050
ROOT = Path(__file__).resolve().parents[1] / "assets" / "music"
TAU = 2*np.pi
# Minor, suspended, then a rising leading tone under the final cadence.
CHORDS = [(38,45,53,57), (34,41,50,53), (41,48,53,57), (36,43,52,55),
          (38,45,53,57), (31,38,46,53), (34,41,50,57), (33,40,49,55)]
MELODY = [[74,69,72,65], [65,67,69,62], [72,76,77,69], [67,64,62,60],
          [62,69,74,76], [77,74,69,67], [65,69,70,74], [73,69,64,61]]


def render(track, bpm, shift, energy):
    beat = 60 / bpm
    mix = np.zeros(round(64*beat*RATE))
    noise = np.random.default_rng(27)

    def add(start, beats, pitch, level, voice="bell"):
        t = np.arange(round(beats*beat*RATE)) / RATE
        f = 440 * 2**((pitch+shift-69)/12)
        angle = TAU*f*t
        k = t/(beats*beat)
        if voice == "strings":
            wavelet = (np.sin(angle+.22*np.sin(29*t)) + .6*np.sin(1.004*angle)
                       + .38*np.sin(2*angle) + .15*np.sin(3*angle))
            wavelet *= np.sin(np.pi*k)**.75
        elif voice == "drum":
            wavelet = (np.sin(2*np.pi*(54*t+1.85*(1-np.exp(-52*t)))) +
                       .25*noise.normal(size=t.shape)*np.exp(-80*t))*np.exp(-10*t)
        elif voice == "brush":
            grains = noise.normal(size=t.shape)
            wavelet = (grains - np.roll(grains, 1)) * np.exp(-33*t)
        elif voice == "pluck":
            wavelet = (np.sin(angle)+.47*np.sin(2*angle)+.18*np.sin(4*angle))*np.exp(-5*k)
        else:
            wavelet = (np.sin(angle)+.35*np.sin(2.002*angle)+.16*np.sin(3.01*angle)
                       +.08*np.sin(5.43*angle)*np.exp(-9*t))*np.exp(-4*k)
        wavelet *= np.minimum(1,t*170) * np.minimum(1,(1-k)*25)
        offset = int(start*beat*RATE)
        mix[(offset+np.arange(len(t))) % len(mix)] += level * wavelet

    for bar in range(16):
        chord = CHORDS[bar%8]
        root = chord[0]
        b = 4*bar
        for note in chord:
            add(b, 4.7, note, .093, "strings")
        for j, note in enumerate(MELODY[bar%8]):
            if not energy and j == 2 and bar < 8:
                continue
            at = b + (0, 1.5, 2, 3)[j]
            if track == "duel" and bar >= 8:
                note += 12 if j in (0, 2) else 0
            add(at, 2.4 if energy else 4.7, note, .21 if j == 0 else .14)
            if bar >= 8:
                add(at+.25, 1.6, note-12, .09, "pluck")
        if energy:
            for j, n in enumerate((0, 1, 2, 1, 0, 3, 2, 1)):
                add(b+j/2,.67,chord[n],.20 if n == 0 else .125,"pluck")
                if j%2:
                    add(b+j/2,.34,0,.055*energy,"brush")
            for at in ((0, 2.5) if energy==1 else (0, .75, 2, 3.5)):
                add(b+at, .85, 0, .47, "drum")
            if bar%4 == 3:
                add(b+3.75, .35, 0, .28, "drum")
        else:
            add(b+2.5,3,chord[2]+12,.09)
    mix += np.roll(mix,int(beat*.75*RATE))*.19 + np.roll(mix,int(RATE*.067))*.11
    mix = np.tanh(mix*1.45)
    with wave.open(str(ROOT/(track+".wav")), "wb") as output:
        output.setparams((1,2,RATE,0,"NONE",""))
        output.writeframes((mix*26500).astype("<i2").tobytes())


if __name__ == "__main__":
    for args in [("vigil",76,0,0), ("steel",116,0,1), ("crown",128,-5,2), ("duel",142,2,2)]:
        render(*args)
