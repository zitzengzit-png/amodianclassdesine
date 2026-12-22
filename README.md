# 抗干扰的语音音频放大电路（模拟电子技术课程设计）

基于 LM324 的音频放大 / 4 kHz 正弦干扰源 / 信号叠加 / **8 阶与 9 阶 Butterworth
有源低通滤波器** / 8 Ω·0.5 W 功放 完整设计与仿真。

- 理论计算与频率/瞬态仿真：**Python**（`python/`）
- 电路原理图：**Multisim 14.3**（`sim/*.ms14`，由 `sim/cir/*.cir` 自动导入生成）
- 设计报告（含参数表与仿真图）：`docs/课程设计报告.docx`

## 目录结构

```
target/             原始任务书、PPT 模板
ideas/              FilterPro 的 8 阶 / 9 阶滤波器设计截图（参数来源）
sim/                Multisim 原理图（.ms14）
sim/cir/            生成原理图用的 SPICE 网表
python/             设计与仿真脚本（MNA 交流求解 + 瞬态 + 出图 + 报告生成）
docs/               设计报告 + 仿真图片/数据（docs/figs）
```

## 主要结果

| 指标 | 8 阶 Butterworth | 9 阶 Butterworth | 要求 |
|---|---|---|---|
| 通带增益（1 kHz） | +0.06 dB | −0.22 dB | 0 dB |
| −3 dB 频率 | 1998 Hz | 1998 Hz | ≈2 kHz |
| 4 kHz 衰减 | **−48.5 dB** | **−54.6 dB** | < −40 dB |
| 过渡带（−3 dB→−40 dB） | 1.54 kHz | 1.32 kHz | < 2 kHz |
| 滚降 | −160 dB/dec | −180 dB/dec | — |

- 前置放大 3×6.7＝300 倍（49.56 dB），20 Hz–20 kHz 波动 < 0.5 dB；
- 正弦波发生器：文氏电桥 4067 Hz（+1.7%），7.63 Vpp，THD≈3.9%，电位器可调至 0.1–2 Vpp；
- 功放：LM324 + BD139/BD140，闭环 20 倍，8 Ω 时满足 0.5 W（需 2 Vrms / 0.354 A）。

## 复现

```bash
cd python
python filters.py        # 滤波器级参数与指标表
python ac_study.py       # 全部交流仿真 + docs/figs/*.png, *.csv
python oscillator.py     # 振荡器环路增益 + 瞬态（频率/幅度/THD）
python system_sim.py     # 滤波测试表 + 1k/4k 瞬态频谱 + 整机幅频
python build_cir.py      # 生成 sim/cir/*.cir（再用 Multisim 导入成 .ms14）
python make_report.py    # 生成 docs/课程设计报告.docx
```
