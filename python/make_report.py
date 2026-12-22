"""make_report.py - build docs/课程设计报告.docx (parameters + simulation
figures + tables).  Numbers come from the Python simulations in this folder.
"""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(HERE, '..', 'docs')
FIG = os.path.join(DOCS, 'figs')

doc = Document()
sec = doc.sections[0]
sec.left_margin = Cm(2.5); sec.right_margin = Cm(2.5)
sec.top_margin = Cm(2.2); sec.bottom_margin = Cm(2.2)

st = doc.styles['Normal']
st.font.name = 'Times New Roman'
st.font.size = Pt(10.5)
st.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

from docx.oxml import OxmlElement


def EA(run, name):
    rPr = run._element.get_or_add_rPr()
    rf = rPr.find(qn('w:rFonts'))
    if rf is None:
        rf = OxmlElement('w:rFonts')
        rPr.append(rf)
    rf.set(qn('w:eastAsia'), name)

fig_no = [0]
tab_no = [0]


def H(text, level=1):
    p = doc.add_heading(text, level=level)
    for r in p.runs:
        r.font.color.rgb = RGBColor(0, 0, 0)
        r.font.name = 'Times New Roman'
        EA(r, '黑体')
    return p


def P(text, bold=False, italic=False, size=None, align=None):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = bold; r.italic = italic
    r.font.name = 'Times New Roman'
    EA(r, '宋体')
    if size: r.font.size = Pt(size)
    if align == 'c': p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(3)
    return p


def BUL(text):
    p = doc.add_paragraph(style='List Bullet')
    r = p.add_run(text)
    r.font.name = 'Times New Roman'
    EA(r, '宋体')
    p.paragraph_format.space_after = Pt(2)
    return p


def TABLE(header, rows, caption=None, widths=None):
    if caption:
        tab_no[0] += 1
        cp = doc.add_paragraph()
        c = cp.add_run('表 %d  %s' % (tab_no[0], caption))
        c.font.size = Pt(9); c.bold = True
        c.font.name = 'Times New Roman'
        EA(c, '黑体')
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    t = doc.add_table(rows=1, cols=len(header))
    t.style = 'Light Grid Accent 1'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, h in enumerate(header):
        hdr[i].text = h
        for pp in hdr[i].paragraphs:
            for r in pp.runs:
                r.bold = True
                r.font.size = Pt(9)
                EA(r, '黑体')
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = str(v)
            for pp in cells[i].paragraphs:
                for r in pp.runs:
                    r.font.size = Pt(9)
                    r.font.name = 'Times New Roman'
                    EA(r, '宋体')
    if widths:
        for i, w in enumerate(widths):
            for row in t.rows:
                row.cells[i].width = Cm(w)
    doc.add_paragraph()
    return t


def FIGURE(name, caption, width=15.0):
    fig_no[0] += 1
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(os.path.join(FIG, name), width=Cm(width))
    cp = doc.add_paragraph()
    c = cp.add_run('图 %d  %s' % (fig_no[0], caption))
    c.font.size = Pt(9)
    c.font.name = 'Times New Roman'
    EA(c, '宋体')
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER


# =====================================================================
t0 = doc.add_paragraph()
t0.alignment = WD_ALIGN_PARAGRAPH.CENTER
r0 = t0.add_run('模拟电子技术课程设计报告')
r0.bold = True; r0.font.size = Pt(20)
r0.font.name = 'Times New Roman'
EA(r0, '黑体')
t1 = doc.add_paragraph()
t1.alignment = WD_ALIGN_PARAGRAPH.CENTER
r1 = t1.add_run('抗干扰的语音音频放大电路')
r1.bold = True; r1.font.size = Pt(15)
r1.font.name = 'Times New Roman'
EA(r1, '黑体')
P('（信号滤波：8 阶 / 9 阶 Butterworth 有源低通滤波器，运放 LM324）', align='c', size=10)

H('1  设计任务与技术指标', 1)
P('设计并制作一个抗高频干扰的音频放大电路：输入信号可以是麦克风、手机音源输出、动圈话筒等；'
  '另外制作一个 4 kHz 的正弦波信号作为干扰源，设计的音频放大电路能滤除该噪声干扰；'
  '输出能驱动喇叭、耳机等设备，播放放大后的声音信号。各模块均预留测试点（Uo1～Uo6），'
  '模块之间用跳线/杜邦线连接，便于分别测试。')
TABLE(['模块', '技术指标（任务书 / PPT）', '本设计取值'],
      [['语音输入', '驻极体话筒（输出电阻大）/动圈话筒/手机音频，跳线选择', '驻极体话筒 + 10 kΩ 偏置、10 kΩ 串联输出电阻'],
       ['音频放大', '最大 300 倍，放大倍数可调；频响 20 Hz–20 kHz', '3 级反相放大，每级 6.7 倍，共 300 倍；输入端 10 kΩ 电位器调节'],
       ['正弦波发生器', '4 kHz，误差 ≤ 5%；输出 0.1 Vpp–2 Vpp 连续可调', '文氏电桥：R＝3.9 kΩ、C＝10 nF（f＝4.08 kHz），二极管稳幅，10 kΩ 电位器调幅'],
       ['信号叠加', '叠加放大后的语音与 4 kHz 正弦波，无明显失真', '反相求和，R1＝R2＝Rf＝10 kΩ（每路 −1）'],
       ['信号滤波', '滤除 2 kHz 以上信号；过渡带 < 2 kHz；通带纹波 < 1 dB；通带增益 0 dB；阻带衰减 < −40 dB（争取 < −60 dB）', '8 阶 / 9 阶 Butterworth，MFB 结构，f0＝2 kHz，每级 −1（0 dB）'],
       ['功率放大', '驱动 8 Ω 喇叭，额定输出 0.5 W；电压增益 0–20 倍连续可调', 'LM324（20 倍）+ BD139/BD140 甲乙类互补射随，±12 V 供电，输入端 10 kΩ 电位器'],
       ['测试条件', '滤波模块测试：断开 Uo4、Uo5，从 Uo4 输入 10 Vpp 正弦波', '仿真中按 10 Vpp 输入计算各频点输出']],
      caption='设计任务与指标', widths=[2.3, 7.8, 6.0])

H('2  总体方案', 1)
FIGURE('fig_block.png', '系统框图（Uo2 语音输入、Uo3 音频放大输出、Uo4 叠加输出、Uo5 滤波输出、Uo6 功放输出）', 15.5)
P('语音信号经语音输入模块（Uo2）送入音频放大电路放大（Uo3），在叠加电路中与 4 kHz 正弦波干扰（Uo3′）相加（Uo4），'
  '再由信号滤波电路滤除 2 kHz 以上的干扰（Uo5），最后经功率放大电路驱动 8 Ω 扬声器（Uo6）。'
  '整条链路各级增益分配：前置 300 倍（+49.5 dB）→ 滤波 0 dB → 功放 0～20 倍（可调）。')

H('3  单元电路设计与参数', 1)

H('3.1  语音输入模块', 2)
P('采用驻极体话筒：漏极经 10 kΩ 电阻接 +5 V 偏置，话筒输出经 1 µF 隔直电容耦合，串 10 kΩ 电阻得到“较大的输出电阻”'
  '（满足任务书要求，也便于与后级用跳线连接）。另预留动圈话筒与手机音频直接输入的接线端，通过跳线选择。'
  '话筒输出约 2～20 mVpp，正好在前置 300 倍的动态范围内。')

H('3.2  音频放大电路（300 倍可调，20 Hz–20 kHz）', 2)
P('单级 LM324 在 300 倍增益时闭环带宽只有 GBW/300 ≈ 3.3 kHz，无法覆盖 20 kHz，因此把 300 倍分配到 3 级，'
  '每级反相放大 6.7 倍：A = −Rf/Rin = −13.4 kΩ/2 kΩ = −6.7，三级总增益 |A|³ = 6.7³ = 300.7（49.56 dB）。'
  '单级闭环带宽 ≈ GBW/7.7 ≈ 130 kHz，三级级联后 −3 dB 带宽仍约 66 kHz，20 Hz–20 kHz 内平坦。'
  '每级输入串 22 µF 隔直电容，与 2 kΩ 输入电阻形成高通，fL = 1/(2π·2 kΩ·22 µF) = 3.6 Hz，保证 20 Hz 处不衰减。'
  '放大倍数由输入端的 10 kΩ 电位器分压实现 0～300 连续可调。')
TABLE(['级', '输入电阻 Rin', '反馈电阻 Rf', '增益', '隔直电容 Cin', '耦合电容（输出）'],
      [['1', '2 kΩ', '13.4 kΩ', '−6.7', '22 µF', '22 µF'],
       ['2', '2 kΩ', '13.4 kΩ', '−6.7', '22 µF', '22 µF'],
       ['3', '2 kΩ', '13.4 kΩ', '−6.7', '22 µF', '22 µF'],
       ['合计', '—', '—', '−300.7（49.56 dB）', 'fL＝3.6 Hz', '—']],
      caption='音频放大电路参数（LM324，±12 V）')

H('3.3  信号叠加电路', 2)
P('采用反相求和电路（虚地求和）：V1（语音）经 10 kΩ 接虚地，V2（4 kHz 干扰）经 10 kΩ 接虚地，反馈电阻 10 kΩ，'
  '则 Vout = −(Rf/R1·V1 + Rf/R2·V2) = −(V1 + V2)，每路增益 −1（0 dB），两路之间互不影响。'
  'LM324 在增益 1 时带宽 1 MHz，1 kHz 与 4 kHz 均不衰减，叠加不会因带宽不足产生失真。')

H('3.4  信号滤波电路（两种方案：8 阶 / 9 阶 Butterworth）', 2)
P('每级采用多路反馈（MFB）二阶低通，运放同相端接地、反相端为虚地，R1＝R2＝R，每级直流增益 −R2/R1＝−1（0 dB）。'
  '其传递函数为：')
P('H(s) = −(R2/R1) / [ 1 + s·C1·R3·R2·(1/R1+1/R2+1/R3) + s²·C1·C2·R2·R3 ]   (R1 = R2 = R)', italic=True, align='c')
P('因此  f0 = 1 / (2π·√(C1·C2·R·R3))，  Q = √(C1·C2·R·R3) / [ C1·(2R3+R) ]。'
  '巴特沃斯型的各级 Q 与 f0 由阶数唯一确定（N 阶：f0 全部相同，Q = 1/[2cos((2k−1)π/2N)]），'
  '把每级按 Q 从小到大排列级联即可。8 阶由 4 个二阶节组成，9 阶由 1 个一阶节（RC＋电压跟随器）＋4 个二阶节组成。')
P('方案一：8 阶 Butterworth（4 级 MFB，FilterPro 精确值，电容全部取 10 nF 便于配值）', bold=True)
TABLE(['级', 'R1＝R2', 'R3', 'C1', 'C2', 'f0 (计算值)', 'Q (计算值)', '目标 Q'],
      [['1', '7.8 kΩ', '3.9 kΩ', '10 nF', '20.79 nF', '2001 Hz', '0.510', '0.51'],
       ['2', '6.62 kΩ', '3.31 kΩ', '10 nF', '28.93 nF', '1999 Hz', '0.601', '0.60'],
       ['3', '4.42 kΩ', '2.21 kΩ', '10 nF', '64.8 nF', '2000 Hz', '0.900', '0.90'],
       ['4', '1550 Ω', '776.3 Ω', '10 nF', '525.43 nF', '2002 Hz', '2.563', '2.56']],
      caption='8 阶滤波器各级参数（f0＝2 kHz，各级增益 −1）', widths=[1.0, 2.2, 2.0, 1.6, 2.0, 2.2, 2.2, 1.8])
P('方案二：9 阶 Butterworth（一阶 RC + 缓冲 + 4 级 MFB，按 E24/E12 标称值取整）', bold=True)
TABLE(['级', 'R1＝R2', 'R3', 'C1', 'C2', 'f0 (计算值)', 'Q (计算值)', '目标 Q'],
      [['一阶', '8.2 kΩ', '—', '10 nF', '—', '1941 Hz', '0.5（实极点）', '—'],
       ['1', '7.5 kΩ', '3.9 kΩ', '10 nF', '22 nF', '1984 Hz', '0.524', '0.53'],
       ['2', '6.2 kΩ', '3.0 kΩ', '10 nF', '33 nF', '2032 Hz', '0.642', '0.65'],
       ['3', '3.3 kΩ', '2.4 kΩ', '10 nF', '82 nF', '1975 Hz', '0.995', '1.00'],
       ['4', '1.2 kΩ', '750 Ω', '10 nF', '680 nF', '2034 Hz', '2.897', '2.88']],
      caption='9 阶滤波器各级参数（f0＝2 kHz，各级增益 −1）', widths=[1.2, 2.2, 2.0, 1.6, 2.0, 2.2, 2.4, 1.8])
P('阶数选择依据：巴特沃斯幅度平方函数 |H|² = 1/[1+(f/fc)^(2N)]。要求在 fc＝2 kHz 处 −3 dB（通带 0 dB）、'
  '4 kHz 处衰减优于 −40 dB，则 20lg[1+(4/2)^(2N)]^0.5 ≥ 40 dB → N ≥ 6.6，取 8 阶时理论值 −48.1 dB，'
  '取 9 阶时 −54.3 dB，均满足“< −40 dB”，9 阶更接近“争取 < −60 dB”的目标（−60 dB 点 4.32 kHz）。'
  '过渡带：从 2 kHz（−3 dB）到 −40 dB 点，8 阶为 3.54 kHz（过渡带 1.54 kHz），9 阶为 3.32 kHz（1.32 kHz），均 < 2 kHz。')

H('3.5  正弦波发生器（4 kHz，0.1～2 Vpp 可调）', 2)
P('采用文氏电桥（Wien bridge）振荡器：串联 RC 与并联 RC 构成正反馈选频网络，f = 1/(2πRC)。'
  '取 R＝3.9 kΩ、C＝10 nF → f = 4.08 kHz（理论误差 +2.0%，在 ±5% 以内）。'
  '放大器为同相放大，Rg＝10 kΩ（反相端到地），反馈 Rf＝20 kΩ＋6.8 kΩ＝26.8 kΩ（起振增益 1+Rf/Rg＝3.68 > 3，保证起振）；'
  '在 Rf 两端并联“两只 1N4148 串联、再反向并联，串 47 kΩ”的限幅网络：振幅增大时二极管导通，等效 Rf 减小，'
  '增益自动降到 3，从而稳幅。按仿真，稳态输出约 7.6 Vpp，THD ≈ 3.9%（限幅带来的奇次谐波）。'
  '输出经一级 LM324 电压跟随器后接 10 kΩ 电位器分压，使输出在 0～7.6 Vpp 连续可调，满足 0.1～2 Vpp 的要求。')
P('振荡频率的精确值与运放相位有关：LM324 在 4 kHz 附近的附加相移很小，仿真（含二极管限幅的非线性）得到 f＝4067 Hz'
  '（误差 +1.7%），满足 ≤5% 的要求。', italic=True)

H('3.6  功率放大电路（8 Ω / 0.5 W，增益 0～20 可调）', 2)
P('LM324 的输出电流只有几十 mA，不能直接驱动 8 Ω 喇叭，因此用“运放 + 互补射极跟随器”的复合结构：'
  '（1）LM324 组成同相放大，Rf＝19 kΩ、Rg＝1 kΩ，闭环增益 1+Rf/Rg＝20；'
  '（2）LM324 输出驱动 BD139（NPN）/BD140（PNP）互补射随器，射极各串 0.22 Ω 均流电阻后并接到 8 Ω 负载；'
  '（3）两管基极之间串两只 1N4148 提供甲乙类偏置（由 2.2 kΩ 电阻从 ±12 V 引入偏置电流），消除交越失真；'
  '（4）反馈取自负载端（射极之后），把输出级包含在环路内，进一步降低失真与输出电阻；'
  '（5）输入 10 kΩ 电位器分压实现 0～20 倍连续可调。')
P('功率核算：P＝0.5 W、RL＝8 Ω → 输出有效值 Vrms＝√(P·RL)＝2 V，峰值 Vp＝2.83 V，峰值电流 Ip＝0.354 A；'
  '±12 V 供电时 LM324 输出可摆动约 ±10.5 V，BD139/BD140 的 Vbe≈0.7 V、饱和压降约 0.3 V，输出 ±2.83 V 余量充足；'
  'BD139 的 hFE≈100，所需基极电流约 3.5 mA，LM324 可以轻松提供。功放静态电流由偏置网络决定，约几 mA。')

H('4  仿真验证（Python）', 1)
H('4.1  仿真方法', 2)
BUL('频域：用自编的改进节点法（MNA）交流求解器（python/mna.py）直接解复数节点方程，电路中的每个电阻、电容、受控源逐点在 10 Hz～200 kHz 对数频率上求解，得到幅频/相频特性。')
BUL('运放模型：理想运放 A0＝1e9；LM324 用单极点模型 A(s)＝A0/(1+s/2πfp)，A0＝1e5（100 dB）、GBW＝1 MHz → fp＝10 Hz，输出电阻 Ro＝100 Ω；另用 GBW＝1.2 MHz、A0＝90 dB 的模型做过灵敏度核对，结论不变。')
BUL('瞬态：滤波器/系统用 2 阶节传递函数与 scipy.signal.lsim 时域仿真；振荡器用 RK4 积分（1N4148 指数模型 + 限幅网络的非线性求解）；并做 FFT 求频率与 THD。')
BUL('所有仿真脚本在 python/ 目录，数据 CSV 与图片在 docs/figs/，可一键重跑（python ac_study.py、oscillator.py、system_sim.py）。')

H('4.2  两种滤波器的幅频特性', 2)
FIGURE('fig_filter_bode.png', '8 阶 / 9 阶滤波器幅频与相频特性（实线 LM324，虚线理想运放）', 15.5)
P('可见 LM324 的有限带宽对 2 kHz 低通滤波器的影响很小：−3 dB 频率从 2020 Hz 变到 1998 Hz（−1.1%），'
  '4 kHz 衰减从 −48.1 dB 变到 −48.5 dB，斜率仍为 −160/−180 dB/dec。原因是各滤波器的工作频率（2 kHz）'
  '远低于 LM324 的单位增益带宽（1 MHz），FilterPro 给出的最低 GBW 要求（8 阶 512 kHz、9 阶 576 kHz）也留有约 2 倍余量。')
TABLE(['指标（Python 仿真，LM324 模型）', '8 阶', '9 阶', '任务书要求'],
      [['通带增益（1 kHz）', '+0.06 dB', '−0.22 dB', '0 dB'],
       ['−3 dB 频率', '1998 Hz', '1998 Hz', '≈ 2 kHz'],
       ['−1 dB 通带边缘', '1850 Hz', '1790 Hz', '纹波 < 1 dB'],
       ['通带纹波（20 Hz–1.5 kHz）', '0.11 dB', '0.43 dB', '< 1 dB'],
       ['4 kHz 处衰减', '−48.5 dB', '−54.6 dB', '< −40 dB'],
       ['−40 dB 频率（过渡带）', '3.54 kHz（1.54 kHz）', '3.32 kHz（1.32 kHz）', '过渡带 < 2 kHz'],
       ['−60 dB 频率', '4.77 kHz', '4.32 kHz', '争取 < −60 dB'],
       ['阻带斜率', '−160 dB/dec', '−180 dB/dec', '—'],
       ['4 kHz 输出（输入 10 Vpp）', '0.039 Vpp', '0.019 Vpp', '—']],
      caption='滤波器仿真结果与指标对照（LM324 模型）', widths=[6.0, 3.2, 3.2, 3.7])

H('4.3  音频放大电路', 2)
FIGURE('fig_preamp_bode.png', '前置放大幅频特性（3×6.7＝300 倍，LM324）', 15.0)
P('1 kHz 处增益 49.56 dB（300.7 倍）；20 Hz 处 49.14 dB，20 kHz 处 49.22 dB（−0.34 dB），20 Hz–20 kHz 内波动 < 0.5 dB；'
  '−3 dB 上限约 60 kHz，满足 20 Hz–20 kHz、最大 300 倍的指标。输入 10 kΩ 电位器分压可使增益 0～300 连续可调。')

H('4.4  信号叠加电路', 2)
FIGURE('fig_summer_bode.png', '叠加电路幅频特性：单路 −1（0 dB），两路同时输入 −2（+6 dB）', 14.5)
P('单路增益在 1 kHz、4 kHz 均为 −0.00 dB（−1），两路同时输入时输出为两路之和的相反数；增益平坦到约 100 kHz，'
  '说明 1 kHz 语音与 4 kHz 干扰的叠加不会因为带宽不足而失真。')

H('4.5  功率放大电路', 2)
FIGURE('fig_poweramp_bode.png', '功放幅频特性（增益 20，负载 8 Ω，LM324+BD139/BD140）', 14.5)
P('低频（100 Hz～1 kHz）增益 26.02 dB（20 倍），与 1+Rf/Rg＝20 一致；4 kHz 处 25.98 dB（−0.04 dB），'
  '20 kHz 处 25.22 dB（−0.8 dB）——因为 20 倍闭环增益下 LM324 的环路带宽仅 GBW/20＝50 kHz，'
  '但滤波器之后的有用信号都在 2 kHz 以下，因此不影响整机指标。若把输入电位器调到最小（0 倍）则输出为 0，实现 0～20 倍连续可调。')
P('功率与驱动核算：8 Ω 负载、0.5 W 需 Vrms＝2 V（Vp＝2.83 V、Ip＝0.354 A）。若让 LM324 直接带 8 Ω 负载，'
  '其 100 Ω 开环输出电阻会把环路增益几乎全部吃掉（仿真中增益在 4 kHz 就下降 3 dB 以上）——'
  '这正是必须加 BD139/BD140 互补射随器（把输出阻抗降到约 1 Ω 以内）的原因；加射随器后 20 kHz 内增益平坦。')

H('4.6  正弦波发生器', 2)
FIGURE('fig_osc_loopgain.png', '文氏电桥振荡器环路增益（起振时增益 3.68，相位在 4 kHz 附近过零）', 14.5)
FIGURE('fig_osc_wave.png', '振荡器起振过程与稳态波形（LM324，稳态 7.63 Vpp、4067 Hz、THD≈3.9%）', 14.5)
P('起振：小信号环路增益 |T|＝1.23（1.77 dB）> 1，满足起振条件；起振后二极管限幅把增益压到 3；'
  '稳态输出 7.63 Vpp（峰值 3.81 V，远低于 ±12 V 电源限幅），FFT 测得 f＝4067 Hz，误差 +1.7%（≤5%），'
  'THD＝3.9%。经 10 kΩ 电位器分压后可在 0～7.63 Vpp 连续调节，覆盖 0.1～2 Vpp 的要求。')

H('4.7  系统联调与滤波模块测试', 2)
P('按任务书测试条件，从 Uo4 输入 10 Vpp 正弦波（断开前后级），逐个频点测量滤波器输出：', )
TABLE(['频率', '8 阶输出', '8 阶衰减', '9 阶输出', '9 阶衰减'],
      [['100 Hz', '10.000 Vpp', '0.0 dB', '9.996 Vpp', '0.0 dB'],
       ['1 kHz', '9.996 Vpp', '0.0 dB', '9.679 Vpp', '−0.3 dB'],
       ['1.9 kHz', '8.333 Vpp', '−1.6 dB', '7.951 Vpp', '−2.0 dB'],
       ['2 kHz', '7.079 Vpp', '−3.0 dB', '6.804 Vpp', '−3.3 dB'],
       ['3 kHz', '0.391 Vpp', '−28.2 dB', '0.259 Vpp', '−31.7 dB'],
       ['4 kHz', '0.039 Vpp', '−48.1 dB', '0.019 Vpp', '−54.3 dB'],
       ['6 kHz', '2.0 mVpp', '−76.3 dB', '1.0 mVpp', '−86.0 dB'],
       ['8 kHz', '0.15 mVpp', '−96.3 dB', '0.04 mVpp', '−108.4 dB'],
       ['10 kHz', '0.03 mVpp', '−111.8 dB', '0.005 mVpp', '−125.9 dB']],
      caption='滤波模块测试表（输入 10 Vpp 正弦波）', widths=[2.6, 3.0, 2.8, 3.0, 2.8])
FIGURE('fig_filter_transient.png', '8 阶滤波器时域仿真：输入 1 kHz 3 Vpp + 4 kHz 0.5 Vpp，输出 4 kHz 分量被抑制 48 dB', 15.0)
P('瞬态仿真（输入 1 kHz 3 Vpp 语音 + 4 kHz 0.5 Vpp 干扰）：输出 1 kHz 为 2.999 Vpp，4 kHz 仅 2.0 mVpp（相对 1 kHz 为 −63.7 dB），'
  '而输入中 4 kHz 相对 1 kHz 为 −15.6 dB，即滤波器提供了约 48 dB 的抑制；9 阶方案为 −69.6 dB（约 54 dB 抑制）。'
  '这与频域结果一致，说明 4 kHz 干扰被有效滤除、语音信号保留。')
FIGURE('fig_system_bode.png', '整机链路幅频特性（前置 300 倍 × 滤波 × 功放 20 倍）', 14.5)
P('整机从 Uo2 到扬声器端的总增益：1 kHz 处 75.6 dB（8 阶）/75.3 dB（9 阶），4 kHz 处 27.4 dB/21.3 dB，'
  '即在 4 kHz 处被压低 48.2 dB/54.0 dB；整机 20 Hz–20 kHz 频段内语音增益平坦，噪声被压低。')

H('5  指标达成情况汇总', 1)
TABLE(['任务书指标', '设计要求', '本设计/仿真结果', '结论'],
      [['音频放大倍数', '最大 300 倍，可调', '300.7 倍（49.56 dB），输入电位器 0～300 可调', '满足'],
       ['音频放大带宽', '20 Hz–20 kHz', '20 Hz 49.14 dB、20 kHz 49.22 dB（波动<0.5 dB）', '满足'],
       ['正弦波频率', '4 kHz ±5%', '4067 Hz（+1.7%）', '满足'],
       ['正弦波幅度', '0.1～2 Vpp 可调', '稳幅 7.63 Vpp，电位器分压 0～7.63 Vpp', '满足'],
       ['叠加电路', '两路叠加无明显失真', '反相求和，每路 −1，带宽 1 MHz', '满足'],
       ['滤波 4 kHz 衰减', '< −40 dB（争取 <−60 dB）', '8 阶 −48.5 dB，9 阶 −54.6 dB', '满足（9 阶接近 −60 dB）'],
       ['滤波通带增益', '0 dB', '+0.06 dB（8 阶）/ −0.22 dB（9 阶）', '满足'],
       ['滤波通带纹波', '< 1 dB', '20 Hz–1.5 kHz：0.11 dB / 0.43 dB', '满足'],
       ['滤波过渡带', '< 2 kHz', '1.54 kHz（8 阶）/ 1.32 kHz（9 阶）', '满足'],
       ['功放输出功率', '8 Ω / 0.5 W', '需 2 Vrms/0.354 A，±12 V 供电 + BD139/140 可提供', '满足'],
       ['功放增益', '0～20 连续可调', '1+Rf/Rg＝20，输入电位器 0～20 可调', '满足']],
      caption='指标达成情况汇总', widths=[3.2, 3.4, 7.3, 1.6])

H('6  Multisim 原理图', 1)
P('按任务书要求，各模块的 Multisim 原理图已生成（sim/ 目录，由 sim/cir/ 中的 SPICE 网表经 Multisim 的“SPICE 网表导入”自动绘制）：')
TABLE(['文件', '内容', '主要元件'],
      [['sim/filter_8th.ms14', '8 阶 Butterworth 低通（4 级 MFB）', 'LM324×4、R×12、C×8'],
       ['sim/filter_9th.ms14', '9 阶 Butterworth 低通（一阶+4 级 MFB）', 'LM324×5、R×14、C×10'],
       ['sim/preamp.ms14', '音频前置放大（3×6.7＝300）', 'LM324×3、R×6、C×3'],
       ['sim/summer.ms14', '信号叠加（反相求和）', 'LM324×1、R×4'],
       ['sim/poweramp.ms14', '功放（LM324+BD139/BD140）', 'LM324×1、BD139/BD140、1N4148×2'],
       ['sim/sinegen.ms14', '4 kHz 文氏电桥振荡器', 'LM324×2、1N4148×4、R、C'],
       ['sim/system.ms14', '整机联调（语音→前置→求和→滤波→功放→8 Ω）', 'LM324×9、BD139/BD140、1N4148×2']],
      caption='Multisim 原理图文件清单', widths=[3.6, 7.4, 5.4])
P('说明：（1）Multisim 的 SPICE 网表导入器对“同一型号的多个运放”有覆盖问题，因此原理图中 4/5/9 个运放分别用了 LM324 系列的不同封装/等级型号'
  '（LM324、LM324D、LM324AD、LM324N、LM324AN、LM324A、LM324J、LM324M、LM324P），电气特性完全相同；实际电路用 1 片 LM324（4 运放）或 2 片即可。'
  '（2）导入器不支持电位器符号，原理图中未画可调电位器（前置放大输入 10 kΩ、功放输入 10 kΩ、振荡器输出 10 kΩ 电位器），'
  '实际焊接时按报告中的位置接入即可。（3）原理图只用于展示与连线核对，所有性能仿真在 Python 中完成（见第 4 节）。', size=9)

H('7  结论与讨论', 1)
BUL('完成了抗干扰语音音频放大电路的全部模块设计：语音输入、300 倍音频放大、4 kHz 正弦波发生器、信号叠加（Uo4）、'
    '8 阶/9 阶 Butterworth 低通滤波（Uo5）、8 Ω/0.5 W 功率放大（Uo6），并给出整机联调链路。')
BUL('两种滤波器均满足任务书指标并留有较大余量：8 阶 4 kHz 衰减 −48.5 dB、9 阶 −54.6 dB（要求 < −40 dB）；'
    '通带 0 dB、纹波 < 1 dB、过渡带 < 2 kHz。9 阶更接近“争取 < −60 dB”，8 阶所用级数少、元件少、更易调试，'
    '建议按实际焊接条件二选一。')
BUL('LM324 是该设计的限制器件：GBW 仅约 1 MHz。滤波器（2 kHz）和前置（每级仅 6.7 倍）受影响很小；'
    '但运放若直接驱动 8 Ω 负载会因输出电阻而无法工作，故功放必须加互补射随器（BD139/BD140）并在环路内取反馈。')
BUL('正弦波发生器用“二极管串 + 47 kΩ”软限幅，稳态 7.63 Vpp、THD 约 3.9%。若需更低失真，可改用“小灯泡/热敏电阻/JFET”'
    '做自动增益控制，代价是调试更复杂；对于“作为 4 kHz 干扰源”的用途，3.9% 的失真完全满足要求（其谐波为 8 kHz、12 kHz，'
    '在滤波后会被进一步衰减 100 dB 以上）。')
BUL('实测时若发现 4 kHz 衰减不够，可优先检查 C1/C2 容值精度（尤其 8 阶第 4 级 525.43 nF，需用 470 nF + 56 nF 并联，'
    '或用 680 nF 按 9 阶方案）。')

H('附录 A  主要元器件清单', 1)
TABLE(['元件', '规格/型号', '数量/位置'],
      [['运算放大器', 'LM324（DIP-14，四运放）', '前置 1 片、滤波 1~2 片、叠加 1/4 片、功放 1/4 片、振荡器 1~2 个单元'],
       ['互补三极管', 'BD139（NPN）、BD140（PNP）', '功放输出级各 1'],
       ['二极管', '1N4148', '功放偏置 2 只、振荡器限幅 4 只'],
       ['电阻', '2 kΩ / 13.4 kΩ / 10 kΩ / 19 kΩ / 1 kΩ / 2.2 kΩ / 0.22 Ω 等', '见各表'],
       ['电容', '10 nF、20.79 nF、28.93 nF、64.8 nF、525.43 nF；22 nF、33 nF、82 nF、680 nF；22 µF', '见各表'],
       ['电位器', '10 kΩ', '前置输入（0～300）、功放输入（0～20）、振荡器输出（0～7.6 Vpp）'],
       ['驻极体话筒', '—', '语音输入 1 只']],
      caption='主要元器件清单', widths=[3.0, 6.8, 7.2])

H('附录 B  仿真与设计文件', 1)
BUL('python/mna.py —— 改进节点法交流求解器（R/L/C、VCVS、运放模型）')
BUL('python/filters.py —— 8 阶/9 阶滤波器建模与指标计算（python filters.py 直接打印表格）')
BUL('python/modules.py —— 前置放大、叠加、功放的电路模型')
BUL('python/ac_study.py —— 全部交流仿真 + 出图（docs/figs/fig_*.png、*.csv）')
BUL('python/oscillator.py —— 文氏电桥振荡器环路增益与瞬态仿真（频率、幅度、THD）')
BUL('python/system_sim.py —— 滤波测试表、1 kHz+4 kHz 瞬态与频谱、整机幅频特性')
BUL('python/build_cir.py —— 生成 sim/cir/*.cir；然后由 Multisim 导入成 sim/*.ms14 原理图')
BUL('docs/figs/ —— 全部仿真图与 csv 数据；docs/课程设计报告.docx —— 本报告')

P('（报告完）', align='c', size=9)

out = os.path.join(DOCS, '课程设计报告.docx')
doc.save(out)
print('saved', out)






