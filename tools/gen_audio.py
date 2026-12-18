#!/usr/bin/env python3
"""Synthesize two public-domain demo arrangements as AAC-LC .m4a assets."""
import os, sys, math, wave, subprocess, json
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO = os.path.join(ROOT, "assets", "audio")
SR = 44100

def nfreq(name):
    # e.g. C#4, Bb3
    map_base = {'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
    n = name[0]; i = 1; acc = 0
    if i < len(name) and name[i] in '#b':
        acc = 1 if name[i] == '#' else -1; i += 1
    octv = int(name[i:])
    midi = 12 * (octv + 1) + map_base[n] + acc
    return 440.0 * (2.0 ** ((midi - 69) / 12.0)), midi

def piano(dur, freq, vel=1.0):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    # slightly inharmonic partials
    out = np.zeros(n, dtype=np.float32)
    for k, amp in enumerate([1.0, 0.46, 0.22, 0.11, 0.055, 0.028, 0.014], start=1):
        f = freq * k * (1.0 + 0.00035 * k * k)
        if f > SR * 0.45: break
        dec = (1.9 + k * 0.55 + freq / 900.0)
        out += amp * np.exp(-t * dec) * np.sin(2 * np.pi * f * t + (0.25 * k))
    # soft hammer attack noise
    atk = int(0.012 * SR)
    if atk < n:
        env = np.minimum(t / 0.004, 1.0) * np.exp(-t * 5.5)
        out = out * env
        rng = np.random.default_rng(int(freq * 10) % 99991)
        out[:atk] += (rng.standard_normal(atk).astype(np.float32) * 0.06 * np.exp(-np.arange(atk) / (0.003 * SR)))
    # release fade at end
    rel = min(n, int(0.08 * SR))
    if rel > 0:
        out[-rel:] *= np.linspace(1.0, 0.0, rel, dtype=np.float32)
    # soft clip
    out = np.tanh(out * 1.1) * vel
    return out

def pluck(dur, freq, vel=1.0):
    n = int(dur * SR); t = np.arange(n, dtype=np.float32) / SR
    out = np.zeros(n, dtype=np.float32)
    for k, amp in enumerate([1.0, 0.55, 0.28, 0.14, 0.07, 0.035], start=1):
        f = freq * k
        if f > SR * 0.45: break
        dec = 4.2 + k * 1.6
        out += amp * np.exp(-t * dec) * np.sin(2 * np.pi * f * t)
    env = np.minimum(t / 0.003, 1.0)
    out *= env
    rel = min(n, int(0.05 * SR))
    out[-rel:] *= np.linspace(1.0, 0.0, rel, dtype=np.float32)
    return out * 0.55 * vel

def pad(dur, freqs, vel=1.0):
    n = int(dur * SR); t = np.arange(n, dtype=np.float32) / SR
    out = np.zeros(n, dtype=np.float32)
    for f in freqs:
        vib = 1.0 + 0.0025 * np.sin(2 * np.pi * 4.6 * t + f)
        phase = 2 * np.pi * f * np.cumsum(vib) / SR
        out += (np.sin(phase) + 0.28 * np.sin(2 * phase) + 0.12 * np.sin(3 * phase))
    att = np.minimum(t / 0.5, 1.0)
    rel = np.minimum((dur - t) / 0.6, 1.0)
    env = np.clip(att, 0, 1) * np.clip(rel, 0, 1)
    return out * env * (0.07 * vel / max(1, len(freqs)))

def bass_note(dur, freq, vel=1.0):
    n = int(dur * SR); t = np.arange(n, dtype=np.float32) / SR
    env = np.minimum(t / 0.015, 1.0) * np.exp(-t * 1.3)
    rel = np.minimum((dur - t) / 0.08, 1.0)
    out = (np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(4 * np.pi * freq * t)) * env * np.clip(rel, 0, 1)
    return out * 0.32 * vel

def add(buf, start_s, wave_data, gain=1.0):
    i0 = int(start_s * SR)
    if i0 >= len(buf): return
    n = min(len(wave_data), len(buf) - i0)
    buf[i0:i0 + n] += wave_data[:n] * gain

def reverb(x, mix=0.22, decay=3.2, length=1.5, seed=7):
    rng = np.random.default_rng(seed)
    n = int(length * SR)
    t = np.arange(n, dtype=np.float32) / SR
    ir = rng.standard_normal(n).astype(np.float32) * np.exp(-t * decay)
    # smooth the IR (low-pass) by cumulative averaging
    k = 12
    ir = np.convolve(ir, np.ones(k, dtype=np.float32) / k, mode='same')
    ir /= np.sqrt(np.sum(ir * ir)) + 1e-9
    total = len(x) + n
    N = 1 << (total - 1).bit_length()
    X = np.fft.rfft(x.astype(np.float32), N)
    H = np.fft.rfft(ir, N)
    wet = np.fft.irfft(X * H, N)[:len(x)].astype(np.float32)
    return x + wet * mix

def master(x, fade_in=0.03, fade_out=2.0):
    x = x - np.mean(x)
    peak = np.max(np.abs(x)) + 1e-9
    x = x / peak * 0.89
    x = np.tanh(x * 1.05) / np.tanh(1.05)
    n = len(x)
    fi = int(fade_in * SR); fo = int(fade_out * SR)
    x[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
    x[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32) ** 1.3
    return x * 0.92

def write_wav(path, x):
    data = np.clip(x, -1, 1)
    pcm = (data * 32767.0).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())

def encode_m4a(wav, m4a, title, artist, album, bitrate='64k'):
    cmd = ['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-i', wav, '-c:a', 'aac', '-b:a', bitrate, '-profile:a', 'aac_low',
           '-movflags', '+faststart', '-metadata', 'title=' + title, '-metadata', 'artist=' + artist, '-metadata', 'album=' + album, m4a]
    subprocess.run(cmd, check=True)

def chord_tones(root):
    root = root.replace('m', '')
    major = {'D': ['D','A','F#'], 'A': ['A','E','C#'], 'G': ['G','D','B'], 'E': ['E','B','G#'], 'C': ['C','G','E'], 'F': ['F','C','A']}
    minor = {'Bm': ['B','F#','D'], 'F#m': ['F#','C#','A'], 'Em': ['E','B','G'], 'Am': ['A','E','C']}
    return minor.get(root, major.get(root, major['D']))

def gen_ode():
    bpm = 108.0; beat = 60.0 / bpm
    bars = []  # (chord, melody list [(note, beats)] or None)
    bars.append(('D', None)); bars.append(('A', None))
    phrase1 = [('F#4',1),('F#4',1),('G4',1),('A4',1),  ('A4',1),('G4',1),('F#4',1),('E4',1), ('D4',1),('D4',1),('E4',1),('F#4',1), ('F#4',1.5),('E4',0.5),('E4',2)]
    phrase2 = [('F#4',1),('F#4',1),('G4',1),('A4',1),  ('A4',1),('G4',1),('F#4',1),('E4',1), ('D4',1),('D4',1),('E4',1),('F#4',1), ('E4',1.5),('D4',0.5),('D4',2)]
    phrase3 = [('E4',1),('E4',1),('F#4',1),('D4',1),   ('E4',1),('F#4',0.5),('G4',0.5),('F#4',1),('D4',1), ('E4',1),('F#4',0.5),('G4',0.5),('F#4',1),('E4',1), ('D4',1),('E4',1),('A3',2)]
    phrase4 = phrase2
    chords = ['D','A','D','A',  'D','A','D','A',  'A','D','A','D',  'D','A','D','D']
    allbars = [('D',None),('A',None)]
    for ph, chs in [(phrase1, ['D','A','D','A']), (phrase2, ['D','A','D','A']), (phrase3, ['A','D','A','A']), (phrase4, ['D','A','D','D'])]:
        # split phrase 16 beats into 4 bars
        idx = 0
        for b in range(4):
            seg = []; total = 0.0
            while idx < len(ph) and total < 4.0 - 1e-6:
                seg.append(ph[idx]); total += ph[idx][1]; idx += 1
            allbars.append((chs[b], seg))
    total_beats = len(allbars) * 4
    total_s = total_beats * beat + 2.4
    buf = np.zeros(int(total_s * SR), dtype=np.float32)
    for bi, (chord, mel) in enumerate(allbars):
        b0 = bi * 4 * beat
        root, third, fifth = chord_tones(chord)
        # pad chord across bar
        padnotes = [nfreq(root + '3')[0], nfreq(third + '3')[0], nfreq(fifth + '3')[0], nfreq(root + '4')[0]]
        add(buf, b0, pad(4 * beat + 0.3, padnotes), 1.15)
        # bass on beat 1 and 3 (octave 2)
        rn = root
        add(buf, b0, bass_note(1.6 * beat, nfreq(rn + '2')[0]), 0.95)
        add(buf, b0 + 2 * beat, bass_note(1.4 * beat, nfreq(rn + '2')[0]), 0.72)
        # broken chord arpeggio (eighths)
        arp = [root + '3', fifth + '3', root + '4', third + '4', fifth + '4', third + '4', root + '4', fifth + '3']
        if bi < 2:
            arp = [root + '2', fifth + '3', root + '3', third + '4', fifth + '4', root + '4', fifth + '4', third + '4']
        seq = [0,1,2,3,4,3,2,1]
        for j in range(8):
            f, _ = nfreq(arp[seq[j]])
            add(buf, b0 + j * 0.5 * beat, pluck(1.1 * beat, f, 0.9 if bi >= 2 else 0.7), 0.55)
        # melody
        if mel is not None:
            t = b0
            for (nm, beats) in mel:
                f, midi = nfreq(nm)
                add(buf, t, piano(beats * beat + 0.35, f, 0.95), 0.92)
                # soft octave shimmer on longer notes
                if beats >= 1.5:
                    add(buf, t + 0.04, piano(beats * beat + 0.2, f * 2.0, 0.5), 0.22)
                t += beats * beat
    # final sustained chord (D major) after tune
    tend = len(allbars) * 4 * beat
    for nm, v in [('D3',0.6),('A3',0.5),('D4',0.55),('F#4',0.5),('A4',0.45),('D5',0.55)]:
        f, _ = nfreq(nm)
        add(buf, tend, piano(2.0, f, 0.7 * v), 1.0)
    buf = reverb(buf, mix=0.20, decay=3.1, length=1.5, seed=3)
    buf = master(buf, 0.02, 2.2)
    wav = os.path.join(AUDIO, "ode.wav"); m4a = os.path.join(AUDIO, "ode.m4a")
    write_wav(wav, buf)
    return len(buf) / SR

def gen_canon():
    bpm = 88.0; beat = 60.0 / bpm
    prog = ['D','A','Bm','F#m','G','D','G','A']
    cycles = 2
    total_bars = len(prog) * cycles + 1
    total_s = total_bars * 4 * beat + 2.2
    buf = np.zeros(int(total_s * SR), dtype=np.float32)
    melody = [ [('F#5',2),('E5',2)], [('D5',2),('C#5',2)], [('B4',2),('A4',2)], [('B4',2),('C#5',2)],
               [('D5',2),('C#5',2)], [('B4',2),('A4',2)], [('G4',2),('F#4',2)], [('G4',2),('E4',2)] ]
    low = {'D':'D3','A':'A2','Bm':'B2','F#m':'F#2','G':'G2'}
    for bi in range(total_bars):
        b0 = bi * 4 * beat
        chord = prog[bi % len(prog)] if bi < len(prog) * cycles else 'D'
        root, third, fifth = chord_tones(chord)
        # pad
        padnotes = [nfreq(root + '3')[0], nfreq(third + '3')[0], nfreq(fifth + '3')[0], nfreq(root + '4')[0]]
        add(buf, b0, pad(4 * beat + 0.25, padnotes, 0.9), 1.0)
        # bass
        rname = root if root in ('D','A','G') else root
        octv = '2'
        add(buf, b0, bass_note(1.9 * beat, nfreq(rname + '2')[0], 0.95), 0.95)
        add(buf, b0 + 2 * beat, bass_note(1.6 * beat, nfreq(rname + '2')[0], 0.7), 0.7)
        # harp arpeggio eighths
        tones = [root + '3', fifth + '3', root + '4', third + '4', fifth + '4', third + '4', root + '4', fifth + '3']
        pattern = [0,1,2,3,4,3,2,1]
        for j in range(8):
            f, _ = nfreq(tones[pattern[j]])
            add(buf, b0 + j * 0.5 * beat, pluck(1.25 * beat, f, 0.9), 0.75)
        # melody cycle 2
        if bi >= len(prog) and bi < len(prog) * cycles:
            t = b0
            for nm, beats in melody[bi - len(prog)]:
                f, _ = nfreq(nm)
                add(buf, t, piano(beats * beat + 0.3, f, 0.85), 0.58)
                add(buf, t + 0.02, pluck(beats * beat * 0.9, f, 0.5), 0.35)
                t += beats * beat
    # final D chord
    tend = len(prog) * cycles * 4 * beat
    for j, nm in enumerate(['D3','A3','D4','F#4','A4','D5','F#5']):
        f, _ = nfreq(nm)
        add(buf, tend + j * 0.045, pluck(2.4, f, 0.85), 0.8)
        add(buf, tend + j * 0.045, piano(2.2, f, 0.6), 0.55)
    buf = reverb(buf, mix=0.24, decay=2.8, length=1.7, seed=11)
    buf = master(buf, 0.02, 2.2)
    wav = os.path.join(AUDIO, "canon.wav"); m4a = os.path.join(AUDIO, "canon.m4a")
    write_wav(wav, buf)
    return len(buf) / SR

def gen_all():
    os.makedirs(AUDIO, exist_ok=True)
    d1 = gen_ode(); d2 = gen_canon()
    info = {"ode": round(d1, 2), "canon": round(d2, 2)}
    open(os.path.join(AUDIO, "durations.json"), "w").write(json.dumps(info))
    print("audio durations:", info)

if __name__ == "__main__":
    gen_all()
