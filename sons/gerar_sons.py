"""Gera a trilha e os efeitos da conta (sintetizados aqui, sem direito autoral de terceiros)."""
import numpy as np, wave, sys
from pathlib import Path
SR = 44100
def salvar(nome, x):
    x = np.clip(x, -1, 1)
    with wave.open(str(nome), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        st = np.stack([x, x], 1) if x.ndim == 1 else x
        w.writeframes((st * 32767).astype(np.int16).tobytes())
def env(n, a=0.005, d=0.2):
    t = np.arange(n) / SR
    return np.minimum(t / a, 1) * np.exp(-t / d)
def trilha(bpm=112, compassos=16, seed=1):
    rng = np.random.default_rng(seed)
    beat = 60 / bpm; total = int(SR * beat * 4 * compassos); out = np.zeros(total)
    def add(sig, t0):
        i = int(t0 * SR); j = min(total, i + len(sig)); out[i:j] += sig[: j - i]
    n = int(SR * 0.35); t = np.arange(n) / SR
    kick = np.sin(2 * np.pi * (50 + 90 * np.exp(-t * 30)) * t) * env(n, 0.002, 0.12) * 0.9
    nh = int(SR * 0.06); hat = rng.standard_normal(nh) * env(nh, 0.001, 0.02) * 0.18
    hat = np.diff(hat, prepend=0)
    ns = int(SR * 0.2); snare = (rng.standard_normal(ns) * 0.35 + np.sin(2*np.pi*190*np.arange(ns)/SR)*0.3) * env(ns, 0.001, 0.07)
    acordes = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]  # Am F C G
    f = lambda m: 440 * 2 ** ((m - 69) / 12)
    for b in range(compassos * 4):
        t0 = b * beat
        add(kick, t0) if b % 2 == 0 else add(snare * 0.8, t0)
        add(hat, t0 + beat / 2); add(hat * 0.6, t0)
        if b % 4 == 0:
            ac = acordes[(b // 4) % 4]; nn = int(SR * beat * 4); tt = np.arange(nn) / SR
            pad = sum(np.sin(2*np.pi*f(m)*tt) + 0.3*np.sin(2*np.pi*2*f(m)*tt) for m in ac) / 6
            add(pad * env(nn, 0.05, 2.5) * 0.5, t0)
            nb = int(SR * beat * 0.9); tb = np.arange(nb) / SR
            for k in range(4):
                add(np.sin(2*np.pi*f(ac[0]-24)*tb) * env(nb, 0.005, 0.25) * 0.45, t0 + k*beat)
        if b % 2 == 1:  # pluck alegre
            m = acordes[(b // 4) % 4][rng.integers(0, 3)] + 12; npk = int(SR * 0.25); tp = np.arange(npk)/SR
            add(np.sign(np.sin(2*np.pi*f(m)*tp)) * env(npk, 0.002, 0.08) * 0.08, t0 + beat/2)
    return out / np.max(np.abs(out)) * 0.8
def whoosh():
    """Swoosh classico de TikTok: ruido filtrado subindo e fechando em um impacto grave curto."""
    n = int(SR * 0.55); t = np.arange(n) / SR; rng = np.random.default_rng(11)
    spec = np.fft.rfft(rng.standard_normal(n)); fr = np.fft.rfftfreq(n, 1 / SR)
    centro = 300 * (14 ** np.clip(t / 0.38, 0, 1))  # 300 Hz -> ~4 kHz
    out = np.zeros(n); passo = 2048
    for i in range(0, n - passo, passo // 2):  # banda movel por janela (STFT simples)
        c = centro[i + passo // 2]
        w = np.hanning(passo); seg = rng.standard_normal(passo) * w
        S = np.fft.rfft(seg); f = np.fft.rfftfreq(passo, 1 / SR)
        S *= np.exp(-0.5 * ((np.log2(np.maximum(f, 1) / c)) / 0.55) ** 2)
        out[i:i + passo] += np.fft.irfft(S)
    sw = np.sin(np.pi * np.clip(t / 0.4, 0, 1)) ** 1.5 * (t < 0.4)
    out = out / np.max(np.abs(out)) * sw
    th = np.maximum(t - 0.30, 0); tom = np.sin(2 * np.pi * (48 + 60 * np.exp(-th * 25)) * th)
    hit = tom * (t >= 0.30) * np.exp(-th / 0.09) * 0.9
    x = out * 0.75 + hit
    return x / np.max(np.abs(x)) * 0.85
def pop():
    n = int(SR * 0.18); t = np.arange(n) / SR
    s = np.sin(2*np.pi*(900 + 1400*np.exp(-t*40))*t) * env(n, 0.001, 0.05)
    return s / np.max(np.abs(s)) * 0.6
if __name__ == "__main__":
    d = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    salvar(d / "trilha.wav", trilha()); salvar(d / "whoosh.wav", whoosh()); salvar(d / "pop.wav", pop())
