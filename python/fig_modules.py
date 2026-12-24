"""fig_modules.py - 每个模块的【原理图】（schemdraw）+【性能曲线】（matplotlib）。

输出（docs/figs/）：
    fig_preamp_sch.png     前置放大器（3 级反相 x6.7 = 300）
    fig_summer_sch.png     反相求和（10k/10k/10k）
    fig_filter8_sch.png    8 阶 MFB 低通（画 1 级 + 4 级参数表）
    fig_filter9_sch.png    9 阶 MFB 低通（RC+跟随器 + MFB 级 + 参数表）
    fig_poweramp_sch.png   功放（LM324 x20 + BD139/BD140 互补射随，8 欧）
    fig_sinegen_sch.png    4 kHz 文氏桥正弦发生器
    fig_filter_scipy.png   本工程 MNA 解 vs SciPy Butterworth 原型（交叉验证）

元件数值全部取自 filters.py / modules.py / build_cir.py，和 sim/cir/*.cir 一致。
"""
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import scipy.signal as sig
import schemdraw
import schemdraw.elements as elm

import filters as F
import modules as M

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei']
plt.rcParams['axes.unicode_minus'] = False

OUT = os.path.join(os.path.dirname(__file__), '..', 'docs', 'figs')
os.makedirs(OUT, exist_ok=True)

FS = 10          # 标注字号
LW = 1.6


def newdraw():
    d = schemdraw.Drawing(show=False)
    d.config(unit=2.2, fontsize=FS, font='Microsoft YaHei')
    return d


def save(d, name):
    path = os.path.join(OUT, name)
    d.save(path, dpi=160)
    print('saved', path)


def wire(d, *pts):
    for a, b in zip(pts[:-1], pts[1:]):
        d.add(elm.Line().at(a).to(b))


def kap(d, p1, p2, label, loc='top'):
    d.add(elm.Capacitor().at(p1).to(p2).label(label, loc=loc))


def res(d, p1, p2, label, loc='top'):
    d.add(elm.Resistor().at(p1).to(p2).label(label, loc=loc))


def opamp(d, p_in1, inverting=True):
    """op-amp with in1 (upper, inverting) at p_in1; returns element"""
    op = elm.Opamp(leads=True).right().at((p_in1[0], p_in1[1] - 0.625))
    if not inverting:            # swap inputs
        op = elm.Opamp(leads=True).anchor('in2').at(p_in1)
    e = d.add(op)
    return e


# ---------------------------------------------------------------------
# 1. MFB low-pass stage (one of the 4 sections)
# ---------------------------------------------------------------------
def mfb_stage(d, x0, y0, R, R3, C2, tag, src='in'):
    """draw one MFB stage; returns x of the output terminal"""
    A = (x0 + 2.6, y0)
    B = (x0 + 5.0, y0)
    d.add(elm.Dot(open=True).at((x0, y0)))
    d.add(elm.Label().at((x0 - 0.35, y0)).label(src, loc='left'))
    res(d, (x0, y0), A, 'R=%.3gk' % (R / 1e3))
    d.add(elm.Dot().at(A))
    d.add(elm.Label().at((A[0], y0 + 0.22)).label('A', loc='bottom', fontsize=FS - 1))
    res(d, A, B, 'R3=%.4gk' % (R3 / 1e3))
    d.add(elm.Dot().at(B))
    d.add(elm.Label().at((B[0], y0 + 0.22)).label('B', loc='bottom', fontsize=FS - 1))

    # op-amp: in1 at B
    e = d.add(elm.Opamp(leads=True).right().at((B[0], y0 - 0.625)))
    outp = (B[0] + 3.415, y0 - 0.625)
    # + input to ground
    in2 = (B[0], y0 - 1.25)
    wire(d, in2, (B[0], y0 - 1.75))
    d.add(elm.Ground().at((B[0], y0 - 1.75)))
    d.add(elm.Label().at((B[0] + 0.35, y0 - 0.62)).label('LM324', loc='right', halign='left'))
    # output terminal
    wire(d, outp, (outp[0] + 1.0, outp[1]))
    xo = outp[0] + 1.0
    d.add(elm.Dot(open=True).at((xo, outp[1])))
    d.add(elm.Label().at((xo - 0.05, outp[1] - 0.28)).label('out', halign='right', valign='top'))

    # R2 feedback (upper rail y = y0 + 1.7)
    y1 = y0 + 1.7
    wire(d, A, (A[0], y1))
    res(d, (A[0], y1), (A[0] + 2.4, y1), 'R=%.3gk' % (R / 1e3))
    wire(d, (A[0] + 2.4, y1), (xo - 0.55, y1), (xo - 0.55, outp[1]))
    # C1 feedback (top rail y = y0 + 2.9)
    y2 = y0 + 2.9
    wire(d, B, (B[0], y2))
    kap(d, (B[0], y2), (B[0] + 1.8, y2), 'C1=10n')
    wire(d, (B[0] + 1.8, y2), (xo + 0.45, y2), (xo + 0.45, outp[1]))
    # C2 from A to ground
    kap(d, A, (A[0], y0 - 1.2), 'C2=%.5gn' % (C2 * 1e9), loc='bottom')
    d.add(elm.Ground().at((A[0], y0 - 1.2)))

    d.add(elm.Dot().at((xo - 0.55, outp[1])))
    d.add(elm.Dot().at((xo + 0.45, outp[1])))
    d.add(elm.Label().at((x0, y2 + 0.9)).label(tag, halign='left', valign='bottom',
                                               fontsize=FS + 1))
    return xo


def note(d, x, y, text, size=9, **kw):
    """multi-line note block (data coordinates, top-left aligned)"""
    d.add(elm.Label().at((x, y)).label(
        text, halign='left', valign='top', fontsize=size,
        font='Microsoft YaHei', **kw))


def title(d, x, y, text, size=12):
    d.add(elm.Label().at((x, y)).label(
        text, halign='left', valign='bottom', fontsize=size,
        font='Microsoft YaHei'))


# ---------------------------------------------------------------------
# 1) 8th order MFB low-pass : one stage + table of the 4 sections
# ---------------------------------------------------------------------
def draw_filter8():
    st = F.F8_STAGES
    d = newdraw()
    mfb_stage(d, 0, 0, st[0]['R'], st[0]['R3'], st[0]['C2'],
              '第 1 级  f0=%.2f kHz  Q=%.2f' % (F.stage_f0_q(st[0]['R'], st[0]['R3'], F.C1, st[0]['C2'])[0] / 1e3,
                                              st[0]['Q']))
    txt = '4 级直接耦合级联（总增益 0 dB，f0 = 2 kHz，8 阶巴特沃斯）\n'
    for i, s in enumerate(st):
        f0, q = F.stage_f0_q(s['R'], s['R3'], F.C1, s['C2'])
        txt += ('    第 %d 级：R1=R2=%.4g kΩ   R3=%.4g kΩ   C1=10 nF   C2=%.4g nF'
                '   f0=%.3f kHz   Q=%.2f\n'
                % (i + 1, s['R'] / 1e3, s['R3'] / 1e3, s['C2'] * 1e9, f0 / 1e3, q))
    note(d, -1.2, -3.2, txt)
    title(d, 0, 5.0, '8 阶巴特沃斯低通滤波器（多路反馈 MFB，LM324，f0 = 2 kHz）')
    save(d, 'fig_filter8_sch.png')


# ---------------------------------------------------------------------
# 2) 9th order : RC + follower input stage, then the 4 MFB sections
# ---------------------------------------------------------------------
def draw_filter9():
    d = newdraw()
    # --- first order RC + unity follower ---
    d.add(elm.Dot(open=True).at((0, 0)))
    d.add(elm.Label().at((-0.35, 0)).label('in', loc='left'))
    res(d, (0, 0), (2.6, 0), '8.2k')
    d.add(elm.Dot().at((2.6, 0)))
    d.add(elm.Label().at((2.8, 0.25)).label('n0', loc='bottom', fontsize=FS - 1))
    kap(d, (2.6, 0), (2.6, -1.2), '10n', loc='bottom')
    d.add(elm.Ground().at((2.6, -1.2)))
    # follower: op-amp with out at y = 0 -> .at(x, -0.625) puts in1 at (x, 0)
    e = d.add(elm.Opamp(leads=True).right().at((4.4, -0.625)))
    outp = (4.4 + 3.415, -0.625)
    wire(d, (2.6, 0), (2.6, -1.25), (4.4, -1.25))          # n0 -> + input
    wire(d, outp, (8.4, -0.625))
    wire(d, (7.9, -0.625), (7.9, 0.9), (4.4, 0.9), (4.4, -0.625))  # feedback to -
    d.add(elm.Dot().at((7.9, -0.625)))
    d.add(elm.Label().at((4.5, -2.1)).label('LM324（电压跟随器）', halign='left', valign='top'))
    d.add(elm.Dot(open=True).at((8.4, -0.625)))
    d.add(elm.Label().at((8.7, -0.625)).label('o0', loc='right'))

    # --- one MFB section below (values of section 1) ---
    st = F.F9_STAGES[0]
    mfb_stage(d, 2.4, -8.8, st['R'], st['R3'], st['C2'], '第 1 个 MFB 级  Q=%.2f' % st['Q'], src='o0')

    txt = '第 1 级为 1 阶 RC（8.2 kΩ/10 nF，f=1.94 kHz）+ 电压跟随器，后接 4 个 MFB 级（直接耦合）\n'
    for i, s in enumerate(F.F9_STAGES):
        f0, q = F.stage_f0_q(s['R'], s['R3'], F.C1, s['C2'])
        txt += ('    第 %d 个 MFB 级：R1=R2=%.4g kΩ   R3=%.4g kΩ   C1=10 nF   C2=%.4g nF'
                '   f0=%.3f kHz   Q=%.2f\n'
                % (i + 1, s['R'] / 1e3, s['R3'] / 1e3, s['C2'] * 1e9, f0 / 1e3, q))
    note(d, -1.2, -13.0, txt)
    title(d, 0, 1.5, '9 阶巴特沃斯低通滤波器（1 阶 RC + 跟随器 + 4 级 MFB，LM324，f0 = 2 kHz）')
    save(d, 'fig_filter9_sch.png')


# ---------------------------------------------------------------------
# 3) pre-amp : one inverting stage (x6.7), three of them in cascade
# ---------------------------------------------------------------------
def draw_preamp():
    d = newdraw()
    d.add(elm.Dot(open=True).at((0, 0)))
    d.add(elm.Label().at((-0.35, 0)).label('in', loc='left'))
    kap(d, (0, 0), (1.9, 0), '22µF')
    d.add(elm.Dot().at((1.9, 0)))
    res(d, (1.9, 0), (4.1, 0), '2k')
    d.add(elm.Dot().at((4.1, 0)))
    d.add(elm.Label().at((4.1, -0.32)).label('n', loc='top', fontsize=FS - 1))
    wire(d, (4.1, 0), (4.9, 0))
    e = d.add(elm.Opamp(leads=True).right().at((4.9, -0.625)))
    outp = (4.9 + 3.415, -0.625)
    wire(d, (4.9, -1.25), (4.9, -1.75))
    d.add(elm.Ground().at((4.9, -1.75)))
    d.add(elm.Label().at((5.4, -0.62)).label('LM324', loc='right', halign='left'))
    # Rf 13.4k feedback
    wire(d, (4.1, 0), (4.1, 1.1))
    res(d, (4.1, 1.1), (7.4, 1.1), '13.4k')
    wire(d, (7.4, 1.1), (8.5, 1.1), (8.5, outp[1]))
    d.add(elm.Dot().at((8.5, outp[1])))
    wire(d, outp, (9.6, outp[1]))
    d.add(elm.Dot(open=True).at((9.6, outp[1])))
    d.add(elm.Label().at((9.9, outp[1])).label('out', loc='right'))
    note(d, -1.2, -2.7,
         '每级：Av = -Rf/Rin = -13.4k/2k = -6.7；三级直接耦合，总增益 = (-6.7)^3 = -300\n'
         '耦合电容 22 µF 与 2 kΩ 决定下限频率 fL = 1/(2πRC) ≈ 3.6 Hz；LM324 的 GBW = 1 MHz\n'
         '→ 每级闭环带宽 ≈ 150 kHz，整机 -3 dB 上限 ≈ 100 kHz，覆盖 20 Hz–20 kHz 音频段（300 倍）')
    title(d, 0, 1.9, '音频前置放大器（3 级反相放大，每级 6.7 倍，总 300 倍，LM324）')
    save(d, 'fig_preamp_sch.png')


# ---------------------------------------------------------------------
# 4) summing amplifier
# ---------------------------------------------------------------------
def draw_summer():
    d = newdraw()
    for y, nm in ((0.9, 'v1 (语音)'), (-0.9, 'v2 (4 kHz 干扰)')):
        d.add(elm.Dot(open=True).at((0, y)))
        d.add(elm.Label().at((-0.35, y)).label(nm, loc='left'))
        res(d, (0, y), (3.0, y), '10k')
    wire(d, (3.0, 0.9), (3.0, 0))
    wire(d, (3.0, -0.9), (3.0, 0))
    d.add(elm.Dot().at((3.0, 0)))
    d.add(elm.Label().at((3.0, 0.28)).label('vn', loc='bottom', fontsize=FS - 1))
    res(d, (3.0, 0), (5.4, 0), '10k')
    wire(d, (5.4, 0), (6.0, 0))
    e = d.add(elm.Opamp(leads=True).right().at((6.0, -0.625)))
    outp = (6.0 + 3.415, -0.625)
    wire(d, (6.0, -1.25), (6.0, -1.75))
    d.add(elm.Ground().at((6.0, -1.75)))
    d.add(elm.Label().at((6.5, -0.62)).label('LM324', loc='right', halign='left'))
    wire(d, outp, (10.8, outp[1]))
    d.add(elm.Dot(open=True).at((10.8, outp[1])))
    d.add(elm.Label().at((11.1, outp[1])).label('out', loc='right'))
    d.add(elm.Dot().at((10.0, outp[1])))
    res(d, (10.0, outp[1]), (10.0, outp[1] - 1.3), '10k', loc='bottom')
    d.add(elm.Ground().at((10.0, outp[1] - 1.3)))
    note(d, -1.2, -2.6,
         'vo = -(v1 + v2) · 10k/10k = -(v1+v2)：两路等权相加（虚地 vn ≈ 0），输出再经 10 kΩ 电阻送后级\n'
         '输入电阻 10 kΩ，闭环增益 -1（0 dB），输出阻抗 < 1 Ω，带宽由 LM324 决定（>100 kHz）')
    title(d, 0, 1.7, '信号相加电路（反相求和放大器，R1 = R2 = Rf = 10 kΩ，LM324）')
    save(d, 'fig_summer_sch.png')


# ---------------------------------------------------------------------
# 5) power amplifier : LM324 x20 + class-AB emitter followers, 8 ohm
# ---------------------------------------------------------------------
def draw_poweramp():
    d = newdraw()
    # ---- input + bias resistor -------------------------------------
    d.add(elm.Dot(open=True).at((0, -1.8)))
    d.add(elm.Label().at((-0.25, -1.8)).label('in', halign='right', valign='center'))
    wire(d, (0, -1.8), (1.2, -1.8))
    d.add(elm.Dot().at((1.2, -1.8)))
    d.add(elm.Label().at((1.5, -2.05)).label('non', halign='left', valign='top',
                                             fontsize=FS - 1))
    res(d, (1.2, -1.8), (1.2, -3.1), '100k', loc='bottom')
    d.add(elm.Ground().at((1.2, -3.1)))
    wire(d, (1.2, -1.8), (3.2, -1.8), (3.2, -0.625))

    # ---- op-amp ----------------------------------------------------
    d.add(elm.Opamp(leads=True).right().at((3.2, 0)))
    outp = (3.2 + 3.415, 0)
    d.add(elm.Label().at((4.1, -0.35)).label('LM324', halign='left', valign='top',
                                             fontsize=FS - 1))

    # ---- feedback: fb node, Rg 1k to gnd, Rf 19k to the output ----
    wire(d, (3.2, 0.625), (2.4, 0.625))
    d.add(elm.Dot().at((2.4, 0.625)))
    d.add(elm.Label().at((2.15, 0.85)).label('fb', halign='right', valign='bottom',
                                             fontsize=FS - 1))
    wire(d, (2.4, 0.625), (2.4, -0.25))
    res(d, (2.4, -0.25), (2.4, -0.95), 'Rg 1k', loc='right')
    d.add(elm.Ground().at((2.4, -0.95)))
    wire(d, (2.4, 0.625), (2.4, 1.9))
    res(d, (2.4, 1.9), (4.8, 1.9), 'Rf 19k')

    # ---- output stage block ----------------------------------------
    bx0, bx1, by = 9.2, 12.0, 1.0
    wire(d, outp, (bx0, 0))
    wire(d, (bx0, by), (bx1, by), (bx1, -by), (bx0, -by), (bx0, by))
    d.add(elm.Label().at(((bx0 + bx1) / 2, 0)).label(
        'BD139 / BD140\n互补射随器\n1N4148×2 偏置\n2.2kΩ 上下偏置电阻',
        halign='center', valign='center', fontsize=FS - 1))
    d.add(elm.Label().at(((bx0 + bx1) / 2, by + 0.15)).label('+12 V', halign='center',
                                                             valign='bottom'))
    d.add(elm.Label().at(((bx0 + bx1) / 2, -by - 0.15)).label('-12 V', halign='center',
                                                              valign='top'))

    # ---- out node, RE 0.22, RL 8 ohm ------------------------------
    xo = 13.4
    wire(d, (bx1, 0), (xo, 0))
    d.add(elm.Dot().at((xo, 0)))
    d.add(elm.Label().at((xo - 0.3, 0.15)).label('out', halign='right', valign='bottom',
                                                 fontsize=FS - 1))
    res(d, (xo, 0), (xo, -1.4), '0.22Ω×2', loc='top')
    d.add(elm.Ground().at((xo, -1.4)))
    wire(d, (xo, 0), (xo + 2.2, 0))
    d.add(elm.Dot().at((xo + 2.2, 0)))
    res(d, (xo + 2.2, 0), (xo + 2.2, -1.4), '8Ω', loc='top')
    d.add(elm.Ground().at((xo + 2.2, -1.4)))
    # feedback wire (Rf -> out)
    wire(d, (4.8, 1.9), (xo, 1.9), (xo, 0))
    d.add(elm.Dot().at((xo, 0)))

    note(d, -1.2, -4.3,
         'Av = 1 + Rf/Rg = 1 + 19k/1k = 20（26 dB）；输入端 10 kΩ 电位器可在 0~20 倍之间连续调节\n'
         '输出级：BD139(NPN)/BD140(PNP) 互补射随，2.2 kΩ + 1N4148×2 提供甲乙类偏置消除交越失真，\n'
         '0.22 Ω 发射极电阻稳定静态电流；8 Ω 扬声器上最大不失真功率 P = U²/(2R) = 0.5 W（U ≈ 2 Vrms）')
    title(d, 0, 2.6, '功率放大器（LM324 同相放大 20 倍 + BD139/BD140 甲乙类互补输出，8 Ω）')
    save(d, 'fig_poweramp_sch.png')


# ---------------------------------------------------------------------
# 6) 4 kHz Wien bridge sine generator
def draw_sinegen():
    d = newdraw()
    # ---- op-amp (4.0, 0): in1 = -, in2 = + ----
    d.add(elm.Opamp(leads=True).right().at((4.0, 0)))
    outp = (4.0 + 3.415, 0)
    d.add(elm.Label().at((5.1, 0.0)).label('LM324', halign='center', valign='center', fontsize=FS - 1))

    # ---- negative feedback: fb node, Rg 10k, Rf 20k + 6.8k ----
    wire(d, (4.0, 0.625), (3.0, 0.625))
    d.add(elm.Dot().at((3.0, 0.625)))
    d.add(elm.Label().at((3.25, 0.85)).label('fb', halign='left', valign='bottom', fontsize=FS - 1))
    wire(d, (3.0, 0.625), (2.3, 0.625), (2.3, -0.45))
    res(d, (2.3, -0.45), (2.3, -1.1), 'Rg 10k', loc='bottom')
    d.add(elm.Ground().at((2.3, -1.1)))
    wire(d, (3.0, 0.625), (3.0, 2.2))
    res(d, (3.0, 2.2), (5.2, 2.2), 'Rf 20k')
    res(d, (5.2, 2.2), (7.4, 2.2), '6.8k')
    wire(d, (7.4, 2.2), (9.8, 2.2), (9.8, 0))
    d.add(elm.Dot().at((9.8, 0)))
    d.add(elm.Label().at((3.0, 3.0)).label('（并联限幅支路：47kΩ + 1N4148×4，跨在 20k+6.8k 上）',
                                          halign='left', valign='bottom', fontsize=FS - 2))

    # ---- Wien network below the axis: out -> R -> x -> C -> vp(+) ----
    wire(d, outp, (10.8, 0))
    d.add(elm.Dot().at((9.8, 0)))
    wire(d, (9.8, 0), (9.8, -2.6))
    res(d, (9.8, -2.6), (7.6, -2.6), 'R 3.9k', loc='top')
    d.add(elm.Dot().at((7.6, -2.6)))
    kap(d, (7.6, -2.6), (5.6, -2.6), 'C 10n', loc='top')
    d.add(elm.Dot().at((5.6, -2.6)))
    wire(d, (5.6, -2.6), (4.0, -2.6), (4.0, -0.625))
    d.add(elm.Label().at((5.35, -2.85)).label('vp', halign='right', valign='top', fontsize=FS - 1))
    res(d, (5.6, -2.6), (5.6, -4.2), 'R 3.9k', loc='right')
    d.add(elm.Ground().at((5.6, -4.2)))
    kap(d, (4.7, -2.6), (4.7, -4.2), 'C 10n', loc='left')
    d.add(elm.Ground().at((4.7, -4.2)))
    wire(d, (4.7, -2.6), (5.6, -2.6))
    d.add(elm.Dot().at((4.7, -2.6)))

    # ---- output buffer ----
    d.add(elm.Label().at((10.75, 0.2)).label('o', halign='left', valign='bottom', fontsize=FS - 1))
    wire(d, (10.8, 0), (10.8, -2.2), (12.6, -2.2), (12.6, -0.625))
    d.add(elm.Opamp(leads=True).right().at((12.6, 0)))
    o2 = (12.6 + 3.415, 0)
    wire(d, o2, (16.2, 0))
    d.add(elm.Dot().at((15.4, 0)))
    wire(d, (15.4, 0), (15.4, 1.2), (12.6, 1.2), (12.6, 0.625))
    d.add(elm.Dot(open=True).at((16.2, 0)))
    d.add(elm.Label().at((16.05, 0.3)).label('buf (4 kHz, 0.1~2 Vpp)', halign='right',
                                            valign='bottom', fontsize=FS - 1))
    d.add(elm.Label().at((13.6, 0.0)).label('LM324', halign='center', valign='center', fontsize=FS - 1))

    note(d, -1.4, -5.0,
         '文氏电桥：f0 = 1/(2πRC) = 1/(2π·3.9k·10nF) = 4.08 kHz；起振要求 Av = 1 + Rf/Rg ≥ 3\n'
         '起振时 Rf = 20k + 6.8k → Av = 3.68 > 3；幅度增大后 1N4148 导通把 6.8k 分流，Av 自动回落到 3 稳幅\n'
         '输出约 4 Vpp，经 10 kΩ 电位器分压 → 0.1~2 Vpp 的 4 kHz 干扰信号；第二级 LM324 跟随器缓冲输出')
    title(d, 0, 3.4, '4 kHz 文氏桥正弦波发生器（LM324，二极管稳幅）')
    save(d, 'fig_sinegen_sch.png')



# ---------------------------------------------------------------------
# 7) cross check : our MNA solver vs SciPy's Butterworth prototype
# ---------------------------------------------------------------------
def db(x):
    return 20 * np.log10(np.maximum(np.abs(x), 1e-30))


def scipy_check(fc=2000.0):
    from mna import IDEAL

    freqs = np.logspace(1, 5.3, 900)
    w = 2 * np.pi * freqs
    H8 = F.analyse(F.build_8th, IDEAL, freqs)
    H9 = F.analyse(F.build_9th, IDEAL, freqs)
    b8, a8 = sig.butter(8, 2 * np.pi * fc, 'low', analog=True)
    b9, a9 = sig.butter(9, 2 * np.pi * fc, 'low', analog=True)
    _, hs8 = sig.freqs(b8, a8, w)
    _, hs9 = sig.freqs(b9, a9, w)

    err8 = np.max(np.abs(db(H8) - db(hs8)))
    err9 = np.max(np.abs(db(H9) - db(hs9)))
    print('max |MNA - SciPy|:  8 阶 %.3f dB,  9 阶 %.3f dB' % (err8, err9))

    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.semilogx(freqs, db(hs8), 'k--', lw=2.2, label='SciPy butter(8) 原型')
    ax.semilogx(freqs, db(H8), color='C0', lw=1.2, label='本工程 MNA 解（8 阶 MFB，理想运放）')
    ax.semilogx(freqs, db(hs9), 'k:', lw=2.2, label='SciPy butter(9) 原型')
    ax.semilogx(freqs, db(H9), color='C3', lw=1.2, label='本工程 MNA 解（9 阶 MFB，理想运放）')
    ax.axhline(-3, color='g', ls=':', lw=1)
    ax.axvline(fc, color='g', ls=':', lw=1)
    ax.set_xlim(10, 2e5)
    ax.set_ylim(-110, 5)
    ax.set_xlabel('频率 (Hz)')
    ax.set_ylabel('幅度 (dB)')
    ax.grid(True, which='both', alpha=0.3)
    ax.legend(fontsize=8, loc='lower left')
    ax.set_title('交叉验证：本工程 MFB 元件值 vs SciPy 巴特沃斯原型（fc = 2 kHz）\n'
                 '最大偏差：8 阶 %.2f dB，9 阶 %.2f dB' % (err8, err9),
                 fontsize=11, family='Microsoft YaHei')
    fig.tight_layout()
    path = os.path.join(OUT, 'fig_filter_scipy.png')
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print('saved', path)
    return err8, err9


if __name__ == '__main__':
    draw_filter8()
    draw_filter9()
    draw_preamp()
    draw_summer()
    draw_poweramp()
    draw_sinegen()
    scipy_check()



