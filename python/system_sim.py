"""system_sim.py - system level checks (filter test table, transient of
1 kHz voice + 4 kHz noise, overall chain response).

The per-stage 2nd order models (f0, Q) are computed from the component
values; LM324 was shown (filters.py / ac_study.py) to shift f-3dB by only
~1 %, so the ideal sections are used here for the transient demo.
"""
import os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy import signal

import filters as F

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei']
plt.rcParams['axes.unicode_minus'] = False
OUT = os.path.join(os.path.dirname(__file__), '..', 'docs', 'figs')


def db(x):
    return 20 * np.log10(np.maximum(np.abs(x), 1e-30))


def filter_tf(tag):
    """return (num, den) of the ideal 2nd-order-section cascade."""
    num, den = [1.0], [1.0]
    if tag == '9':
        f0 = 1.0 / (2 * np.pi * F.F9_REAL['R'] * F.F9_REAL['C'])
        n, d = [1.0], [1.0 / (2 * np.pi * f0), 1.0]
        num = np.polymul(num, n); den = np.polymul(den, d)
        stages = F.F9_STAGES
    else:
        stages = F.F8_STAGES
    for st in stages:
        f0, Q = F.stage_f0_q(st['R'], st['R3'], F.C1, st['C2'])
        w0 = 2 * np.pi * f0
        n, d = [1.0], [1.0 / w0 ** 2, 1.0 / (Q * w0), 1.0]
        num = np.polymul(num, n); den = np.polymul(den, d)
    return num, den


def filter_gain(tag, freqs):
    num, den = filter_tf(tag)
    w = 2 * np.pi * np.asarray(freqs, dtype=float)
    return signal.freqs(num, den, w)[1]


if __name__ == '__main__':
    # ------------------------------------------------------------
    # 1) filter test table: input 10 Vpp (as required by the PPT test)
    # ------------------------------------------------------------
    print('=== filter test: Vin = 10 Vpp ===')
    print('  f(Hz) | 8th Vout(Vpp) | 8th dB | 9th Vout(Vpp) | 9th dB')
    for f0 in (100, 1000, 1900, 2000, 3000, 4000, 6000, 8000, 10000, 20000):
        h8 = abs(filter_gain('8', [f0])[0])
        h9 = abs(filter_gain('9', [f0])[0])
        print('  %6d | %8.3f      | %6.1f | %8.3f      | %6.1f' %
              (f0, 10 * h8, 20 * np.log10(h8 + 1e-30), 10 * h9, 20 * np.log10(h9 + 1e-30)))

    # ------------------------------------------------------------
    # 2) transient : 1 kHz voice (3 Vpp) + 4 kHz noise (0.5 Vpp)
    # ------------------------------------------------------------
    fs = 2e6
    T = 20e-3
    t = np.arange(int(T * fs)) / fs
    vin = 1.5 * np.sin(2 * np.pi * 1000 * t) + 0.25 * np.sin(2 * np.pi * 4000 * t)

    for tag, label in (('8', '8 阶'), ('9', '9 阶')):
        num, den = filter_tf(tag)
        sys = signal.TransferFunction(num, den)
        tout, vout, _ = signal.lsim(sys, U=vin, T=t)
        m = t > t[-1] - 5e-3
        # spectrum on steady state
        seg = vout[m]
        N = len(seg)
        NF = 1 << 20
        sp = np.fft.rfft(seg * np.hanning(N), NF)
        fr = np.fft.rfftfreq(NF, 1 / fs)

        def amp(f0):
            k = np.argmin(np.abs(fr - f0))
            return 4 * abs(sp[k]) / N
        a1 = amp(1000); a4 = amp(4000)
        print('%s: out 1 kHz %.3f Vpp, 4 kHz %.4f Vpp (%.1f dB rel. 1 kHz)' %
              (label, 2 * a1, 2 * a4, 20 * np.log10(a4 / a1)))
        np.savetxt(os.path.join(OUT, 'filter_transient_%s.csv' % tag),
                   np.c_[t * 1e3, vin, vout], delimiter=',',
                   header='t_ms,vin_V,vout_V', comments='', encoding='utf-8')
        if tag == '8':
            fig, ax = plt.subplots(2, 1, figsize=(9, 7))
            ax[0].plot(t * 1e3, vin, lw=0.8, label='输入 (1 kHz 3 Vpp + 4 kHz 0.5 Vpp)')
            ax[0].plot(t * 1e3, vout, lw=0.8, label='输出')
            ax[0].set_xlim(15, 18); ax[0].set_xlabel('时间 (ms)')
            ax[0].set_ylabel('电压 (V)'); ax[0].grid(True, alpha=0.3)
            ax[0].legend(fontsize=8); ax[0].set_title('8 阶滤波器：时域响应')
            ax[1].semilogy(fr[1:], 20 * np.log10(np.abs(sp[1:]) + 1e-12), lw=0.8)
            ax[1].set_xlim(100, 20000); ax[1].set_ylim(-120, 20)
            ax[1].set_xlabel('频率 (Hz)'); ax[1].set_ylabel('幅度 (dB)')
            ax[1].grid(True, which='both', alpha=0.3)
            ax[1].set_title('输出频谱：4 kHz 干扰被抑制 48 dB')
            fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig_filter_transient.png'), dpi=150)
            plt.close(fig)

    # ------------------------------------------------------------
    # 3) overall chain response (voice path Uo2 -> speaker)
    # ------------------------------------------------------------
    freqs = np.logspace(1, 5.3, 600)
    w = 2 * np.pi * freqs
    s = 1j * w
    # preamp: 3 x (6.7) with high-pass 3.6 Hz
    fL = 1 / (2 * np.pi * 2e3 * 22e-6)
    Hpre = (6.7 * s / (s + 2 * np.pi * fL)) ** 3
    # power amp: gain 20, pole at GBW/20 = 50 kHz
    Hpa = 20.0 / (1 + s / (2 * np.pi * 50e3))
    fig, ax = plt.subplots(figsize=(9, 4.8))
    for tag, lab, col in (('8', '8 阶滤波器', 'tab:blue'), ('9', '9 阶滤波器', 'tab:orange')):
        Hf = filter_gain(tag, freqs)
        ax.semilogx(freqs, db(Hpre * Hf * Hpa), label=lab, color=col)
    ax.axvspan(20, 20000, color='g', alpha=0.07, label='音频 20 Hz-20 kHz')
    ax.axvline(4000, color='r', ls=':', lw=1.2)
    ax.set_xlim(10, 200000); ax.set_ylim(-60, 90)
    ax.set_xlabel('频率 (Hz)'); ax.set_ylabel('总增益 (dB)')
    ax.grid(True, which='both', alpha=0.3); ax.legend(fontsize=8)
    ax.set_title('整机链路幅频特性（前置 300 × 滤波 × 功放 20）')
    fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig_system_bode.png'), dpi=150)
    plt.close(fig)

    for f0 in (1000, 4000):
        vals = []
        for tag in ('8', '9'):
            g = abs(Hpre[np.argmin(np.abs(freqs - f0))] *
                    filter_gain(tag, [f0])[0] *
                    Hpa[np.argmin(np.abs(freqs - f0))])
            vals.append(20 * np.log10(g))
        print('system gain @%d Hz: 8th %.1f dB, 9th %.1f dB' % (f0, vals[0], vals[1]))
