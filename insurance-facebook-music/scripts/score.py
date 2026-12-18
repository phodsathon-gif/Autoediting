"""Small, repeatable instrumental scores. All sounds are synthesized locally."""
from functools import lru_cache

import numpy as np

RATE = 24000
# tempo, bass roots and voicings, melodic fills (beat, MIDI pitch)
SONGS = {
    "bounce": (108, [(41,57,60,64,67),(43,59,62,65,69),(40,55,59,62,67),(45,55,60,64,71)],
               [[(0,76),(.75,79),(1.5,81),(3,72)],[(2,74),(2.5,71),(3.5,67)],
                [(.5,71),(1.25,74),(2,79)],[(2.5,76),(3,72),(3.75,67)]]),
    "sunny": (96, [(38,54,57,61,64),(45,56,59,61,64),(47,54,57,62,66),(43,55,59,62,66)],
              [[(.5,69),(1,73),(2.5,76)],[(1.5,71),(2,73),(3,69)],
               [(0,66),(.75,69),(1.5,74)],[(2,71),(3,69)]]),
    "cafe": (78, [(39,55,58,62,65),(36,55,58,62,63),(41,56,60,63,67),(34,56,60,62,65)],
             [[(.5,70),(1.5,74),(2,77)],[(2.5,75),(3.33,70)],
              [(1,68),(1.67,72),(3,67)],[(2,65),(3.33,62)]])
}


@lru_cache(maxsize=96)
def tone(key, voice):
    length, decay, ratio, index = {
        "bass": (0.84, 3.4, 1, .48), "keys": (2.4, 2.7, 2, .64),
        "pluck": (1.1, 6.0, 1, 1.6), "bell": (1.55, 4, 3, .58)
    }[voice]
    t = np.arange(int(length * RATE)) / RATE
    phase = t * 2*np.pi * 440 * 2**((key-69)/12)
    y = np.sin(phase + index*np.exp(-11*t)*np.sin(phase*ratio))
    y += .18*np.sin(phase*2.002)*np.exp(-5*t) + .09*np.sin(phase*3)*np.exp(-9*t)
    return (y * (1-np.exp(-340*t)) * np.exp(-decay*t)
            * np.clip((length-t)*55, 0, 1)).astype('f')


def score(style):
    tempo, chords, fills = SONGS[style]
    beat = 60/tempo
    n = round(32 * beat * RATE)
    track = np.zeros((n, 2), 'f')
    rng = np.random.default_rng(91)
    t = np.arange(int(.46*RATE))/RATE
    noise = rng.standard_normal(len(t))
    kick = np.sin(2*np.pi*(54*t+2.15*(1-np.exp(-45*t)))) * np.exp(-12*t)
    hat = np.diff(noise,prepend=0) * np.exp(-58*t)
    snare = (.48*noise+.45*np.sin(t*1170))*np.exp(-25*t)

    def play(when, wave, gain, pan=0):
        start = round(when*beat*RATE) % n
        y = wave[:,None] * (gain*rng.uniform(.91,1.06)*np.array([1-pan,1+pan]))
        m = min(len(y),n-start)
        track[start:start+m] += y[:m]
        if m<len(y):
            track[:len(y)-m] += y[m:]

    for bar in range(8):
        b = bar*4
        root,*notes = chords[bar%4]
        swing = .13 if style=='cafe' else .035
        for j in range(8):
            play(b+j/2+(j%2)*swing,hat,.024 if j%2 else .013, .26)
        for j in (0,2 if style!='bounce' else 2.5):
            play(b+j,kick,.31 if style!='cafe' else .19)
        for j in (1,3):
            play(b+j+.014,snare,.135 if style=='bounce' else .08,-.14)
        for j,pitch in [(0,root),(1.5+swing,root+7),(2.5,root+12)]:
            play(b+j,tone(pitch,'bass'),.32 if j==0 else .19)
        hits={'bounce':[0,1.5,2.75,3.5],'sunny':[0,.75,1.5,2.5,3.5],'cafe':[0,2.64]}
        for j in hits[style]:
            for k,pitch in enumerate(notes):
                play(b+j+k*.012,tone(pitch,'pluck' if style=='sunny' else 'keys'),
                     (.087 if j else .115), (k-1.5)*.22)
        if bar<4 or bar%2:
            for j,pitch in fills[bar%4]:
                if bar>=4:
                    pitch=notes[2]+12 if j<3 else notes[1]+12
                play(b+j,tone(pitch,'bell' if style=='bounce' else 'keys'),.13,-.12)
    # Circular stereo delay leaves a continuous tail across the loop seam.
    return track + .13*np.roll(track[:,::-1],round(beat*.75*RATE),axis=0)
