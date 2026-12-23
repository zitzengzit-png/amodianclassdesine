# 抗干扰的语音音频放大电路（模拟电子技术课程设计）

基于 **LM324** 的：语音输入 → 音频放大(×300 可调) → 信号叠加(+4 kHz 干扰) →
**8 阶 / 9 阶 Butterworth 有源低通滤波(2 kHz)** → 8 Ω/0.5 W 功放，以及 4 kHz 文氏桥正弦波发生器。

- 理论计算与仿真：**Python**（`python/`）
- 原理图：**Multisim 14.3**（`sim/*.ms14`，由 `sim/cir/*.cir` 自动导入）
- 设计报告：`docs/课程设计报告.docx`（参数表 + 仿真图）
- 原理图预览图：`sim/preview/*.png`（由 Multisim 导出，便于快速看排版）

## 目录结构

```
target/                 原始任务书、PPT 模板
ideas/                  FilterPro 8 阶 / 9 阶滤波器截图（参数来源）
sim/                    Multisim 原理图 .ms14（7 张）
sim/cir/                生成原理图的 SPICE 网表（python/build_cir.py 生成）
sim/preview/            每张原理图导出的 PNG 预览
python/                 设计/仿真/出图/报告生成脚本
docs/                   设计报告 docx
docs/figs/              仿真曲线 PNG + csv 数据
tools/ms14xml/          .ms14(=压缩 XML) 的解压/压缩与重排脚本
```

## 主要结果（Python 仿真，LM324 模型 A0=100 dB, GBW=1 MHz, Ro=100 Ω）

| 指标 | 8 阶 Butterworth | 9 阶 Butterworth | 任务书要求 |
|---|---|---|---|
| 通带增益 (1 kHz) | +0.06 dB | −0.22 dB | 0 dB |
| −3 dB 频率 | 1998 Hz | 1998 Hz | ≈2 kHz |
| −1 dB 通带边缘 | 1850 Hz | 1790 Hz | 纹波 < 1 dB |
| 4 kHz 衰减 | **−48.5 dB** | **−54.6 dB** | < −40 dB |
| −40 dB 点（过渡带） | 3.54 kHz (1.54 kHz) | 3.32 kHz (1.32 kHz) | 过渡带 < 2 kHz |
| −60 dB 点 | 4.77 kHz | 4.32 kHz | 争取 < −60 dB |
| 滚降斜率 | −160 dB/dec | −180 dB/dec | — |

其它模块：
- 前置放大：3×6.7＝300.7 倍 (49.56 dB)，20 Hz–20 kHz 波动 <0.5 dB；
- 信号叠加：反相求和 −(v1+v2)，每路 −1 (0 dB)，平坦至 ~100 kHz；
- 功放：LM324 + BD139/BD140 互补射随，闭环 20 倍（26.0 dB），20 kHz −0.8 dB；8 Ω/0.5 W 需 2 Vrms、0.354 A；
- 正弦波发生器：文氏桥 R=3.9 k、C=10 n → 4067 Hz(+1.7%)，7.63 Vpp，THD≈3.9%（可经电位器调到 0.1–2 Vpp）；
- 联调：输入 1 kHz 3 Vpp + 4 kHz 0.5 Vpp，4 kHz 被压 −63.7 dB（相对 1 kHz），即滤波提供 48 dB 抑制。

## 复现

```bash
cd python
python filters.py         # 滤波器级参数与指标表
python ac_study.py        # 全部交流仿真 + docs/figs/*.png, *.csv
python oscillator.py      # 振荡器环路增益 + 瞬态(频率/幅度/THD)
python system_sim.py      # 滤波测试表 + 1k/4k 瞬态频谱 + 整机幅频
python build_cir.py       # 生成 sim/cir/*.cir
python make_report.py     # 生成 docs/课程设计报告.docx
```

Multisim 原理图生成流程：`sim/cir/*.cir` → `multisim.exe <cir>` 自动导入 → 另存为 `.ms14`
（导入要等“导入网表进度”对话框消失后再保存，否则只有元件没有连线）。

## Multisim 原理图清单（sim/）

| 文件 | 内容 | 主要元件 |
|---|---|---|
| filter_8th.ms14 | 8 阶 Butterworth 低通（4 级 MFB） | LM324×4、R×12、C×8 |
| filter_9th.ms14 | 9 阶 Butterworth 低通（1 阶 RC+缓冲 + 4 级 MFB） | LM324×5、R×14、C×10 |
| preamp.ms14 | 音频前置放大 3×6.7＝300 | LM324×3、R×6、C×3 |
| summer.ms14 | 信号叠加（反相求和 10 k/10 k/10 k） | LM324×1、R×4 |
| poweramp.ms14 | 功放 LM324+BD139/BD140，8 Ω/0.5 W | LM324×1、BD139/BD140、1N4148×2 |
| sinegen.ms14 | 4 kHz 文氏桥正弦波发生器 | LM324×2、1N4148×4 |
| system.ms14 | 整机联调：语音→前置→求和(+4k)→8 阶滤波→功放→8 Ω | LM324×9、BD139/BD140、1N4148×2 |

## 已知的坑 / 说明

1. **同名多运放覆盖**：Multisim 的 SPICE 导入器遇到多个同型号运放，只保留最后一个。
   解决办法：给每个运放用 LM324 系列不同封装型号（LM324/LM324D/LM324AD/LM324N/LM324AN/LM324A/LM324J/LM324M/LM324P），
   电气特性相同，实际用 1~3 片 LM324 即可。
2. **不同子型号引脚顺序不同**（已按型号自动换序，见 `python/build_cir.py` 的 `fix_pin_order`）：
   - LM324 / LM324A / LM324AD / LM324AN / LM324P：`IN−, IN+, OUT, VS+, VS−`
   - LM324D / LM324N / LM324J / LM324M：`IN+, IN−, VS+, VS−, OUT`
3. **`.ms14` 是压缩 XML**：`tools/ms14xml/`（`cw.cpp` + `db.def` 调用 NI 自带 `CCompressUtil`）
   可解压/回压；已用它重排元件坐标与导线（`relayout_f8d.py`）。
4. **排版现状**：`filter_8th.ms14` 已按其文氏桥草图风格重排（9 网格、反馈在上、C2 在下、
   VCC/VEE 轨、地就近、直角走线；折点 89→46、导线长 66900→8494，网表逐条一致）。
   其余 6 张目前仍是“引脚修正后的 Multisim 导入原布局”，待按同一模板重排。
5. 电位器（前置输入 10 k、功放输入 10 k、振荡器输出 10 k）未画进原理图（导入器不支持电位器符号），
   参数见报告。
6. `sim/课程设计仿真.ms14` 是作者手画的文氏桥（排版参考用）。

## 讨论 / 下一步

- 按模板继续重排 `filter_9th`、`preamp`、`summer`、`poweramp`、`sinegen`、`system`；
- （可选）把电位器、语音输入（驻极体话筒）模块也画进原理图；
- 依据实际焊接情况把 8 阶/9 阶二选一，给出器件容差影响。
