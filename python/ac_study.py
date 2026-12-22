"""ac_study.py - AC (frequency domain) study of the analog filter pair and
of the amplifier blocks.  Produces CSV data + PNG figures in docs/figs.
"""
import os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from mna import IDEAL, LM324
import filters as F
import modules as M

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei']
plt.rcParams['axes.unicode_minus'] = False

OUT = os.path.join(os.path.dirname(__file__), '..', 'docs', 'figs')
os.makedirs(OUT, exist_ok=True)


def db(x):
    return 20 * np.log10(np.maximum(np.abs(x), 1e-30))


freqs = np.logspace(1, 5.3, 900)

# ---------------------------------------------------------------
# 1) filters: 8th and 9th order, ideal vs LM324
# ---------------------------------------------------------------
H8i = F.analyse(F.build_8th, IDEAL, freqs)
H8l = F.analyse(F.build_8th, LM324, freqs)
H9i = F.analyse(F.build_9th, IDEAL, freqs)
H9l = F.analyse(F.build_9th, LM324, freqs)

np.savetxt(os.path.join(OUT, 'filter_bode.csv'),
           np.c_[freqs, db(H8i), db(H8l), db(H9i), db(H9l)],
           delimiter=',', header='f_Hz,H8_ideal_dB,H8_LM324_dB,H9_ideal_dB,H9_LM324_dB',
           comments='', encoding='utf-8')

fig, ax = plt.subplots(2, 1, figsize=(9, 8), sharex=True)
for H, lab, st in ((H8i, '8 阶 理想运放', '--'), (H8l, '8 阶 LM324', '-'),
                   (H9i, '9 阶 理想运放', '--'), (H9l, '9 阶 LM324', '-')):
    ax[0].semilogx(freqs, db(H), st, label=lab, lw=1.6)
    ax[1].semilogx(freqs, np.angle(H, deg=True), st, label=lab, lw=1.4)
ax[0].axhline(-40, color='r', ls=':', lw=1.2, label='指标 −40 dB')
ax[0].axvline(2000, color='g', ls=':', lw=1.2)
ax[0].axvline(4000, color='orange', ls=':', lw=1.2)
ax[0].set_ylim(-100, 5); ax[0].set_ylabel('幅频 (dB)')
ax[0].grid(True, which='both', alpha=0.3); ax[0].legend(fontsize=8, ncol=2)
ax[1].set_ylabel('相频 (°)'); ax[1].set_xlabel('频率 (Hz)')
ax[1].grid(True, which='both', alpha=0.3)
ax[0].set_title('8 阶 / 9 阶 巴特沃斯低通滤波器（MFB，f0 = 2 kHz，增益 0 dB）')
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig_filter_bode.png'), dpi=150)
plt.close(fig)

# ---------------------------------------------------------------
# 2) preamp : 3 stages x 6.7 = 300, Cin = 22 uF
# ---------------------------------------------------------------
M.PRE_CIN = 22e-6
Hpi = M.freqresp(M.build_preamp, IDEAL, freqs)
Hpl = M.freqresp(M.build_preamp, LM324, freqs)
np.savetxt(os.path.join(OUT, 'preamp_bode.csv'), np.c_[freqs, db(Hpi), db(Hpl)],
           delimiter=',', header='f_Hz,ideal_dB,LM324_dB', comments='', encoding='utf-8')
fig, ax = plt.subplots(figsize=(9, 4.5))
ax.semilogx(freqs, db(Hpi), '--', label='理想')
ax.semilogx(freqs, db(Hpl), label='LM324')
ax.axvspan(20, 20000, color='g', alpha=0.08, label='20 Hz - 20 kHz')
ax.axhline(49.54, color='r', ls=':', lw=1)
ax.set_xlim(1, 200000); ax.set_ylim(30, 55)
ax.set_xlabel('频率 (Hz)'); ax.set_ylabel('增益 (dB)')
ax.grid(True, which='both', alpha=0.3); ax.legend(fontsize=8)
ax.set_title('音频前置放大（3 级 x 6.7 = 300 倍，LM324）')
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig_preamp_bode.png'), dpi=150)
plt.close(fig)

# ---------------------------------------------------------------
# 3) summing amplifier : single input and both inputs
# ---------------------------------------------------------------
Hs = M.freqresp(M.build_summer, LM324, freqs)
c1, o1 = M.build_summer(LM324)
c1.elems = [e for e in c1.elems if e[0] != 'V']
c1.V('v1', '0', 1.0)
Hs1 = c1.ac(freqs)[o1]
fig, ax = plt.subplots(figsize=(9, 4.5))
ax.semilogx(freqs, db(Hs1), label='单路增益 (v1->out)')
ax.semilogx(freqs, db(Hs), '--', label='两路同时输入 (v1 = v2)')
ax.axhline(0, color='r', ls=':', lw=1)
ax.set_xlim(10, 200000); ax.set_ylim(-12, 10)
ax.set_xlabel('频率 (Hz)'); ax.set_ylabel('增益 (dB)')
ax.grid(True, which='both', alpha=0.3); ax.legend(fontsize=8)
ax.set_title('信号叠加电路（反相求和，R1 = R2 = Rf = 10 kΩ，LM324）')
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig_summer_bode.png'), dpi=150)
plt.close(fig)

# ---------------------------------------------------------------
# 4) power amplifier : gain = 20 (1 + Rf/Rg), 8 ohm load
# ---------------------------------------------------------------
Hpa_i = M.freqresp(M.build_poweramp, IDEAL, freqs)
Hpa_l = M.freqresp(M.build_poweramp, LM324, freqs)
np.savetxt(os.path.join(OUT, 'poweramp_bode.csv'), np.c_[freqs, db(Hpa_i), db(Hpa_l)],
           delimiter=',', header='f_Hz,ideal_dB,LM324_dB', comments='', encoding='utf-8')
fig, ax = plt.subplots(figsize=(9, 4.5))
ax.semilogx(freqs, db(Hpa_i), '--', label='理想 (增益 20)')
ax.semilogx(freqs, db(Hpa_l), label='LM324 (增益 20)')
ax.axhline(26.02, color='r', ls=':', lw=1)
ax.set_xlim(10, 200000); ax.set_ylim(0, 30)
ax.set_xlabel('频率 (Hz)'); ax.set_ylabel('增益 (dB)')
ax.grid(True, which='both', alpha=0.3); ax.legend(fontsize=8)
ax.set_title('功放级（LM324 + BD139/BD140，闭环增益 20，负载 8 Ω）')
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig_poweramp_bode.png'), dpi=150)
plt.close(fig)

# ---------------------------------------------------------------
# summary numbers
# ---------------------------------------------------------------
def spec_table(tag, H):
    m = F.metrics(freqs, H)
    def fat(dbl):
        idx = np.where(db(H) <= dbl)[0]
        return freqs[idx[0]] if len(idx) else float('nan')
    band = (freqs >= 20) & (freqs <= 1900)
    print('%-10s gain=%.2f dB  f-3dB=%6.1f  f-1dB=%6.1f  f-40dB=%6.1f  f-60dB=%6.1f  '
          '4k=%6.1f dB  ripple(20-1.9k)=%.3f dB  slope=%.1f dB/dec' %
          (tag, m['gain'], m['f3'], fat(-1), fat(-40), fat(-60), m['spot'][4000],
           float(db(H)[band].max() - db(H)[band].min()), m['slope']))


spec_table('8th ideal', H8i)
spec_table('8th LM324', H8l)
spec_table('9th ideal', H9i)
spec_table('9th LM324', H9l)
for f0 in (20, 100, 1000, 10000, 20000):
    i = np.argmin(np.abs(freqs - f0))
    print('preamp   %6g Hz: ideal %.2f dB  LM324 %.2f dB' % (f0, db(Hpi)[i], db(Hpl)[i]))
for f0 in (100, 1000, 4000, 10000, 20000):
    i = np.argmin(np.abs(freqs - f0))
    print('poweramp %6g Hz: ideal %.2f dB  LM324 %.2f dB' % (f0, db(Hpa_i)[i], db(Hpa_l)[i]))
print('summer single-input gain @1k: %.2f dB' % db(Hs1)[np.argmin(np.abs(freqs - 1000))])
print('figs written to', OUT)
