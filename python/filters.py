"""filters.py - 8th / 9th order Butterworth multiple-feedback low-pass
filters (FilterPro values, f0 = 2 kHz, gain 0 dB) analysed with an ideal
op-amp and with the LM324 model.

Each MFB stage:
      o--R1--+----R3----+--------o
             |          |        |
             C2         |        |
             |          C1       |
            gnd         |        |
                       (-)  out -+
                   op-amp (+)=gnd
R1 = R2 = R  (unity inverting gain -1)
"""
import numpy as np
from mna import Circuit, opamp_diff, IDEAL, LM324, LM324_TYP, LM324_BAD

C1 = 10e-9

# ---- FilterPro 8th order (Q = 0.51, 0.60, 0.90, 2.56), exact values ----
F8_STAGES = [
    dict(R=7.8e3, R3=3.9e3, C2=20.79e-9, Q=0.51),
    dict(R=6.62e3, R3=3.31e3, C2=28.93e-9, Q=0.60),
    dict(R=4.42e3, R3=2.21e3, C2=64.8e-9, Q=0.90),
    dict(R=1550.0, R3=776.3, C2=525.43e-9, Q=2.56),
]

# ---- FilterPro 9th order (real pole + Q = 0.53, 0.65, 1.00, 2.88) ----
F9_REAL = dict(R=8.2e3, C=10e-9)
F9_STAGES = [
    dict(R=7.5e3, R3=3.9e3, C2=22e-9, Q=0.53),
    dict(R=6.2e3, R3=3.0e3, C2=33e-9, Q=0.65),
    dict(R=3.3e3, R3=2.4e3, C2=82e-9, Q=1.00),
    dict(R=1.2e3, R3=750.0, C2=680e-9, Q=2.88),
]


def stage_f0_q(R, R3, C1, C2):
    w0 = 1.0 / np.sqrt(C1 * C2 * R * R3)
    Q = np.sqrt(C1 * C2 * R * R3) / (C1 * (2 * R3 + R))
    return w0 / (2 * np.pi), Q


def add_mfb(c, src, out, st, model):
    A = out + '$A'
    B = out + '$B'
    c.R(src, A, st['R'])       # R1
    c.R(out, A, st['R'])       # R2
    c.R(A, B, st['R3'])        # R3
    c.C(B, out, C1)            # C1 (feedback)
    c.C(A, '0', st['C2'])      # C2 (shunt)
    opamp_diff(c, '0', B, out, model)


def build_8th(model=LM324):
    c = Circuit()
    c.V('in', '0', 1.0)
    prev = 'in'
    for k, st in enumerate(F8_STAGES):
        out = 'o%d' % (k + 1)
        add_mfb(c, prev, out, st, model)
        prev = out
    return c, 'o%d' % len(F8_STAGES)


def build_9th(model=LM324):
    c = Circuit()
    c.V('in', '0', 1.0)
    # first order RC + unity buffer
    c.R('in', 'n0', F9_REAL['R'])
    c.C('n0', '0', F9_REAL['C'])
    opamp_diff(c, 'n0', 'o0', 'o0', model)
    prev = 'o0'
    for k, st in enumerate(F9_STAGES):
        out = 'o%d' % (k + 1)
        add_mfb(c, prev, out, st, model)
        prev = out
    return c, 'o%d' % len(F9_STAGES)


def analyse(builder, model, freqs):
    c, out = builder(model)
    sol = c.ac(freqs)
    return sol[out]


def metrics(freqs, H):
    mag = np.abs(H)
    db = 20 * np.log10(mag + 1e-30)
    # -3 dB frequency (first crossing below -3 dB relative to LF gain)
    ref = db[0]
    idx = np.where(db < ref - 3)[0]
    f3 = freqs[idx[0]] if len(idx) else float('nan')
    # passband ripple between 20 Hz and 2 kHz (relative to LF)
    band = (freqs >= 20) & (freqs <= 2000)
    ripple = float(db[band].max() - db[band].min())
    # attenuation at spot frequencies
    spot = {}
    for f0 in (100, 1000, 2000, 4000, 8000, 16000):
        spot[f0] = float(np.interp(np.log10(f0), np.log10(freqs), db))
    # slope near 8kHz..16kHz in dB/dec
    i1 = np.argmin(np.abs(freqs - 8000))
    i2 = np.argmin(np.abs(freqs - 16000))
    slope = float((db[i2] - db[i1]) / np.log10(freqs[i2] / freqs[i1]))
    return dict(f3=f3, ripple=ripple, spot=spot, slope=slope, gain=float(db[0]))


if __name__ == '__main__':
    print('stage values check:')
    for tag, stages in (('8th', F8_STAGES), ('9th', F9_STAGES)):
        for k, st in enumerate(stages):
            f0, Q = stage_f0_q(st['R'], st['R3'], C1, st['C2'])
            print('  %s stage%d  f0=%.1f Hz  Q=%.3f  (target %.2f)' %
                  (tag, k + 1, f0, Q, st['Q']))
    f0, _ = 1 / (2 * np.pi * F9_REAL['R'] * F9_REAL['C']), 0
    print('  9th real pole f0=%.1f Hz' % f0)

    freqs = np.logspace(1, 5.4, 900)
    for tag, builder in (('8th', build_8th), ('9th', build_9th)):
        print('\n=== %s order ===' % tag)
        for m in (IDEAL, LM324, LM324_TYP, LM324_BAD):
            H = analyse(builder, m, freqs)
            mt = metrics(freqs, H)
            print('  %-16s gain=%.2f dB  f-3dB=%7.1f Hz  ripple(20-2k)=%.3f dB  '
                  '4k=%.1f dB  8k=%.1f dB  16k=%.1f dB  slope=%.1f dB/dec' %
                  (m['name'], mt['gain'], mt['f3'], mt['ripple'],
                   mt['spot'][4000], mt['spot'][8000], mt['spot'][16000], mt['slope']))
