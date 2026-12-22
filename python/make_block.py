"""make_block.py - draw the system block diagram (docs/figs/fig_block.png)."""
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrow, FancyBboxPatch

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei']
plt.rcParams['axes.unicode_minus'] = False
OUT = os.path.join(os.path.dirname(__file__), '..', 'docs', 'figs', 'fig_block.png')

fig, ax = plt.subplots(figsize=(13, 4.2))
ax.set_xlim(0, 13); ax.set_ylim(0, 4)
ax.axis('off')

blocks = [
    (0.1, '语音输入', '驻极体/动圈话筒\n或手机音频\n(Uo2)'),
    (2.1, '音频放大', '3×6.7＝300 倍\n20 Hz–20 kHz\n(Uo3)'),
    (4.2, '信号叠加', '反相求和\n10k/10k/10k\n(Uo4)'),
    (6.3, '信号滤波', '8 阶/9 阶 Butterworth\nMFB，f0＝2 kHz\n(Uo5)'),
    (8.4, '功率放大', 'LM324＋BD139/140\n0–20 倍，8 Ω /0.5 W\n(Uo6)'),
    (10.5, '扬声器', '8 Ω\n0.5 W'),
]
w, h, y = 1.85, 1.5, 1.3
for x, name, desc in blocks:
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.05,rounding_size=0.1',
                                fc='#eaf2fb', ec='#2c6fbb', lw=1.5))
    ax.text(x + w / 2, y + h - 0.32, name, ha='center', va='center', fontsize=13, weight='bold')
    ax.text(x + w / 2, y + h / 2 - 0.35, desc, ha='center', va='center', fontsize=9)

# noise generator above the summer
ax.add_patch(FancyBboxPatch((4.2, 2.95), w, 0.85, boxstyle='round,pad=0.05,rounding_size=0.1',
                            fc='#fdf3e3', ec='#c98a1c', lw=1.5))
ax.text(4.2 + w / 2, 3.45, '正弦波发生器', ha='center', va='center', fontsize=12, weight='bold')
ax.text(4.2 + w / 2, 3.12, '4 kHz，0.1–2 Vpp 可调', ha='center', va='center', fontsize=9)
ax.add_patch(FancyArrow(4.2 + w / 2, 2.93, 0, -0.1, width=0.03, head_width=0.15, head_length=0.12, color='#c98a1c'))
ax.text(4.2 + w / 2 + 0.3, 2.62, '4 kHz 干扰', fontsize=9, color='#c98a1c')

for i in range(len(blocks) - 1):
    x0 = blocks[i][0] + w
    ax.add_patch(FancyArrow(x0, y + h / 2, 0.32, 0, width=0.04, head_width=0.18, head_length=0.12, color='k'))

ax.set_title('抗干扰语音音频放大电路 系统框图', fontsize=14)
fig.tight_layout()
fig.savefig(OUT, dpi=150)
print('saved', OUT)
