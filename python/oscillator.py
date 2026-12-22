"""oscillator.py - 4 kHz Wien-bridge sine generator with LM324.

Design:
  * Wien network   R = 3.9 k, C = 10 nF  ->  f = 1/(2*pi*R*C) = 4.08 kHz
  * non-inverting amplifier  Rg = 10 k, Rf = 20 k + (6.8 k || two
    anti-parallel 1N4148 diodes)   (gain 3.68 at start-up, settles to 3)
  * output amplitude set by a 10 k potentiometer (0 .. 5 Vpp -> 0.1..2 Vpp)
"""
import os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from mna import Circuit, opamp_diff, LM324
import modules as M

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei']
plt.rcParams['axes.unicode_minus'] = False
OUT = os.path.join(os.path.dirname(__file__), '..', 'docs', 'figs')

R_W = 3.9e3
C_W = 10e-9
RF = 26.8e3       # 20k + 6.8k, two anti-parallel diode strings across it
RS = 47e3        # series resistor of the diode limiter (softens limiting)
RG = 10e3
IS = 2.52e-9      # 1N4148
NVT = 1.75 * 25.85e-3
VSAT = 10.5


def f_th():
    return 1.0 / (2 * np.pi * R_W * C_W)


# ---------------------------------------------------------------------
# small-signal loop gain (diodes not conducting -> Rf = 20k + 6.8k)
# ---------------------------------------------------------------------
def loop_gain(freqs):
    """T(s) = A_cl(s) * beta_wien(s)"""
    c = Circuit()
    c.V('vp', '0', 1.0)
    c.R('fb', '0', RG)
    c.R('fb', 'o', RF)
    opamp_diff(c, 'vp', 'fb', 'o', LM324)
    A = c.ac(freqs)['o']
    w = 2 * np.pi * freqs
    s = 1j * w
    Zs = R_W + 1.0 / (s * C_W)
    Zp = R_W / (1.0 + s * R_W * C_W)
    beta = Zp / (Zs + Zp)
    return A * beta


# ---------------------------------------------------------------------
# transient simulation (RK4) of the Wien bridge oscillator
# ---------------------------------------------------------------------
_vd_last = [0.0]


def _id_pair(vd):
    import math
    return 2.0 * IS * math.sinh(vd / (2.0 * NVT))


def _vd_of_branch(V):
    """solve Vd + RS*Id(Vd) = V for the series-R + diode-string branch."""
    import math
    vd = V
    for _ in range(40):
        idd = _id_pair(vd)
        f = vd + RS * idd - V
        df = 1.0 + RS * 2.0 * IS * math.cosh(vd / (2.0 * NVT)) / (2.0 * NVT)
        step = f / df
        vd -= step
        if abs(step) < 1e-12:
            break
    return vd


def branch_v(I):
    """voltage across  Rf || (RS + 2 x 1N4148 anti-parallel)  for current I."""
    import math
    v = _vd_last[0]
    if (v > 0) != (I > 0) or abs(v) > 3.0:
        v = I * RF
    v = max(min(v, 3.0), -3.0)
    for _ in range(40):
        vd = _vd_of_branch(v)
        idd = _id_pair(vd)
        did = 2.0 * IS * math.cosh(vd / (2.0 * NVT)) / (2.0 * NVT)
        dvd_dv = 1.0 / (1.0 + RS * did)
        f = v / RF + idd - I
        df = 1.0 / RF + did * dvd_dv
        step = f / df
        v -= step
        if abs(step) < 1e-12:
            break
    _vd_last[0] = v
    return v


def amp_out(vp):
    """op-amp output voltage for input vp (Rg to gnd, Rf||diodes to out)."""
    I = vp / RG
    return vp + branch_v(I)


def simulate(T=0.02, dt=2e-7, vp0=1e-3):
    n = int(T / dt)
    t = np.arange(n) * dt
    vp = vp0
    vx = 0.0

    def deriv(vp, vx):
        vo = amp_out(vp)
        vo = max(min(vo, VSAT), -VSAT)
        dvp = ((vo - vx) / R_W - vp / R_W) / C_W
        dvx = dvp + (vo - vx) / (R_W * C_W)
        return dvp, dvx, vo

    out = np.zeros(n)
    for i in range(n):
        k1p, k1x, vo = deriv(vp, vx)
        k2p, k2x, _ = deriv(vp + 0.5 * dt * k1p, vx + 0.5 * dt * k1x)
        k3p, k3x, _ = deriv(vp + 0.5 * dt * k2p, vx + 0.5 * dt * k2x)
        k4p, k4x, _ = deriv(vp + dt * k3p, vx + dt * k3x)
        vp += dt / 6 * (k1p + 2 * k2p + 2 * k3p + k4p)
        vx += dt / 6 * (k1x + 2 * k2x + 2 * k3x + k4x)
        out[i] = vo
    return t, out


if __name__ == '__main__':
    f_th_e = f_th()
    print('theoretical f = %.1f Hz (error %.2f %%)' % (f_th_e, (f_th_e / 4000 - 1) * 100))

    freqs = np.logspace(1, 5.5, 900)
    T = loop_gain(freqs)
    i = np.argmin(np.abs(np.angle(T, deg=True)))
    print('small-signal: |T| at %.0f Hz = %.3f (%.2f dB), phase=%.1f deg' %
          (freqs[i], abs(T[i]), 20 * np.log10(abs(T[i])), np.angle(T[i], deg=True)))
    # frequency where phase = 0
    ph = np.angle(T, deg=True)
    idx = np.where(np.diff(np.sign(ph)))[0]
    print('phase zero crossings at:', ['%.1f Hz' % freqs[k] for k in idx[:5]])

    t, vo = simulate(T=0.02, dt=2e-7)
    steady = vo[int(len(vo) * 0.6):]
    amp_pp = steady.max() - steady.min()
    print('steady-state output: %.2f Vpp (peak %.2f V)' % (amp_pp, steady.max()))
    # frequency & THD from steady-state
    N = 1 << 15
    seg = steady[-N:] * np.hanning(N)
    NF = 1 << 20
    sp = np.fft.rfft(seg, NF)
    fr = np.fft.rfftfreq(NF, t[1] - t[0])
    k = np.argmax(np.abs(sp))
    f_osc = fr[k]
    harm = []
    for h in range(2, 6):
        kk = np.argmin(np.abs(fr - h * f_osc))
        harm.append(abs(sp[kk]) / abs(sp[k]))
    thd = np.sqrt(sum(x * x for x in harm)) * 100
    print('oscillation f = %.1f Hz (error %.2f %%), THD = %.2f %%' %
          (f_osc, (f_osc / 4000 - 1) * 100, thd))

    fig, ax = plt.subplots(2, 1, figsize=(9, 7))
    ax[0].semilogx(freqs, 20 * np.log10(np.abs(T)), label='|T| (dB)')
    ax[0].axhline(0, color='r', ls=':', lw=1)
    ax[0].axvline(4000, color='g', ls=':', lw=1)
    ax[0].set_ylabel('环路增益 (dB)'); ax[0].set_xlabel('频率 (Hz)')
    ax[0].grid(True, which='both', alpha=0.3); ax[0].legend(fontsize=8)
    ax[0].set_title('文氏电桥振荡器环路增益（LM324，二极管截止时增益 3.68）')
    ax[1].semilogx(freqs, np.angle(T, deg=True))
    ax[1].axhline(0, color='r', ls=':', lw=1)
    ax[1].axvline(4000, color='g', ls=':', lw=1)
    ax[1].set_ylabel('相位 (°)'); ax[1].set_xlabel('频率 (Hz)')
    ax[1].grid(True, which='both', alpha=0.3)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig_osc_loopgain.png'), dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(2, 1, figsize=(9, 7))
    ax[0].plot(t * 1e3, vo, lw=0.8)
    ax[0].set_xlabel('时间 (ms)'); ax[0].set_ylabel('vo (V)')
    ax[0].grid(True, alpha=0.3); ax[0].set_title('起振过程（LM324，±12 V）')
    m = t > t[-1] - 2e-3
    ax[1].plot(t[m] * 1e3, vo[m], lw=1.0)
    ax[1].set_xlabel('时间 (ms)'); ax[1].set_ylabel('vo (V)')
    ax[1].grid(True, alpha=0.3); ax[1].set_title('稳态波形（%.2f Vpp, %.0f Hz, THD %.1f%%）' %
                                                 (amp_pp, f_osc, thd))
    fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig_osc_wave.png'), dpi=150)
    plt.close(fig)

    np.savetxt(os.path.join(OUT, 'osc_wave.csv'), np.c_[t * 1e3, vo], delimiter=',',
               header='t_ms,vo_V', comments='', encoding='utf-8')
