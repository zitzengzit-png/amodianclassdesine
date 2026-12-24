# 抗干扰的语音音频放大电路（模拟电子技术课程设计）

基于 **LM324** 的整机链路：

```
语音输入 → 前置放大(×300 可调) → 信号叠加(+4 kHz 干扰) → 8 阶 / 9 阶 Butterworth 低通(2 kHz) → 功放(8 Ω/0.5 W)
                                                   4 kHz 文氏桥正弦波发生器 ────────────────┘
```

- 理论计算与数值仿真：**Python**（`python/`）
- 原理图：**Multisim 14.3**（`sim/*.ms14`）
- 设计报告：`docs/课程设计报告.docx`
- 原理图预览：`sim/preview/*.png`

## 目录结构

```
target/                 原始任务书、PPT 模板
ideas/                  FilterPro 8 阶 / 9 阶滤波器截图（参数来源）
sim/                    Multisim 原理图 .ms14
  filter_8th.ms14          ← 原生元件 + 手排布线（现用）
  filter_8th_imported.ms14 ← 旧的 SPICE 导入版（留档）
  课程设计仿真.ms14         ← 作者手画的文氏桥，作为“原生元件样本库”使用
sim/cir/                SPICE 网表（python/build_cir.py 生成）
sim/preview/            每张原理图由 Multisim 导出的 PNG
python/                 设计 / 仿真 / 出图 / 报告生成
docs/                   设计报告 docx、模块性能汇总、Multisim 调研笔记
docs/figs/              仿真曲线 PNG + csv
tools/ms14xml/          .ms14 的读写、重排、手排布线、验证脚本
tools/multisim-ms14-builder/  .ms14 编解码 + XML 编辑 + 自动布线的第三方库
```

## 主要结果（Python 仿真，LM324：A0=100 dB、GBW=1 MHz、Ro=100 Ω）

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

- 前置放大：3×6.7 = 300.7 倍 (49.56 dB)，20 Hz–20 kHz 波动 < 0.5 dB；
- 信号叠加：反相求和 −(v1+v2)，每路 −1 (0 dB)，平坦至 ~100 kHz；
- 功放：LM324 + BD139/BD140 互补射随，闭环 20 倍 (26.0 dB)，20 kHz −0.8 dB；8 Ω/0.5 W 需 2 Vrms、0.354 A；
- 正弦波发生器：文氏桥 R=3.9 k、C=10 n → 4067 Hz (+1.7%)，7.63 Vpp，THD≈3.9%；
- 联调：输入 1 kHz 3 Vpp + 4 kHz 0.5 Vpp，4 kHz 被压 −63.7 dB（相对 1 kHz），即滤波提供 48 dB 抑制。

## 复现（Python）

```bash
cd python
python filters.py         # 滤波器级参数与指标表
python ac_study.py        # 全部交流仿真 + docs/figs/*.png, *.csv
python fig_modules.py     # 每个模块的原理图(schemdraw) + 与 SciPy 巴特沃斯原型对照
python oscillator.py      # 振荡器环路增益 + 瞬态(频率/幅度/THD)
python system_sim.py      # 滤波测试表 + 1k/4k 瞬态频谱 + 整机幅频
python build_cir.py       # 生成 sim/cir/*.cir
python make_report.py     # 生成 docs/课程设计报告.docx
```

依赖：numpy / scipy（自写 MNA 求解 + `scipy.signal` 原型对照）、schemdraw（原理图）、matplotlib（曲线）。
逐模块「原理图 + 性能」清单见 `docs/模块性能汇总.md`。

## Multisim 原理图（sim/）

| 文件 | 内容 | 现状 |
|---|---|---|
| `filter_8th.ms14` | 8 阶 Butterworth 低通（4 级 MFB，LM324） | **原生元件 + 手排布线**（现用） |
| `filter_8th_imported.ms14` | 同上，SPICE 导入版 | 留档（网表导入件无法仿真，见“坑”） |
| `filter_9th.ms14` | 9 阶低通（1 阶 RC + 4 级 MFB） | SPICE 导入版 |
| `preamp.ms14` | 前置放大 3 级 ×6.7 | SPICE 导入版 |
| `summer.ms14` | 反相求和（+4 kHz 干扰） | SPICE 导入版 |
| `poweramp.ms14` | 功放 LM324 + BD139/BD140 | SPICE 导入版 |
| `sinegen.ms14` | 4 kHz 文氏桥 | SPICE 导入版 |
| `system.ms14` | 整机联调 | SPICE 导入版 |
| `课程设计仿真.ms14` | 作者手画的文氏桥 | **原生元件样本库**（克隆源） |

### filter_8th.ms14 怎么来的（`tools/ms14xml/build_f8.py`）

不再用 SPICE 导入，也不调 `ReplaceComponent` 放库里的元件（本机 Multisim 14.3 对该接口对 R/C/运放一律崩溃），
而是**从作者手画的 `sim/课程设计仿真.ms14` 克隆原生元件**：

| 用途 | 克隆源 | 说明 |
|---|---|---|
| 横放电阻（R_in / R3 / R_fb） | `R2`（或 R3/R6/R7） | 引脚左右各 45 |
| 竖放电阻（RL / V1） | `R1`（或 R4） | 引脚上下各 45 |
| 横放电容（C1） | `C3` | 引脚左右各 45 |
| 竖放电容（C2） | `C1` | 引脚上下各 45 |
| 运放 | `U1..U4` | LM224_6 模型，引脚 `1IN+ 1IN- VS+ VS- 1OUT` |
| 电源 / 地 | `VCC` / `VEE` / `0` | `0` 克隆成 `GND1..GND10` |
| 输入源 | 克隆 `R1` | 把 `CiaSpiceTmpltExprt` 改成 `v%p %t1 %t2 dc 0 ac 1 sin(0 1 1000 0 0 0)`，值 1 |

摆放：`place_pin(comp, pin, x, y)` —— 先放到 (0,0) 读引脚偏移，再按目标坐标放，引脚精确落格点。
坐标沿用旧版 `relayout_f8f.py` 的教科书版式：

```
PITCH=207  AX0=108  YM=288(主行)  YC1=198  YFB=126  YVCC=54  YVEE=522
R_in (AX-54..AX-9, 288)   R3 (AX+9..AX+54, 288)   R_fb (AX..AX+45, 126)
C1 (AX+45..AX+90, 198)    C2 竖 (AX, 306..351)     运放 IN- (AX+63,288) OUT (AX+153,270)
输出节点 (AX+162, 270)    每级 1IN+ 就地接 GND (AX+36,234)  C2 地 (AX,378)
```

布线：**手排**（自动布线器在 207 级距下“走不通”，出来的线也绕）。每条 net 直接调

```python
c.wire_net(net, {(x, y): (pid, conn), ...}, links, junctions)
```

`links` 每段是直角折线、**两端必须是引脚或结点**，`junctions` 是三岔点；脚本会检查悬空端点。

```bash
python tools/ms14xml/build_f8.py sim/filter_8th.ms14 4        # 重建
python tools/ms14xml/build_f8.py tmp.ms14 4 ascii             # 顺带打 ASCII 草图
```

### 校验流程（每次改完必做）

1. `probe.ps1 -f <ms14> -out log.txt`（COM `OpenFile` + `ReportNetlist`）→ 逐网核对网表；
2. `python tools/ms14xml/guitest.py <ms14>` → **直接起 Multisim GUI**，看窗口标题是否出现、进程是否存活（COM 能打开不代表界面能打开，崩不崩只有 GUI 知道）；
3. `getimage.ps1 -ms14 a.ms14 -png sim/preview/a.png` → 导出预览 PNG。

期望的网表（4 级）：

```
in = V1.1 R11.1
a1 = R11.2 R12.1 R13.1 C12.1        b1 = R13.2 C11.1 U1A.1IN-
o1 = C11.2 R12.2 U1A.1OUT R21.1     （o2/o3 同理，o4 接 RL.1）
VCC = VCC.VCC + U1A..U1D 的 VS+     VEE = VEE.VCC + U1A..U1D 的 VS-
0   = 10×GND + 4×C2.2 + 4×1IN+ + V1.2 + RL.2
```

## 已知的坑（本轮踩到的，都是血泪）

1. **COM `ReplaceComponent` 不能用**：本机 Multisim 14.3 对占位换 R/C/LM324/电源/地 一律
   `Access violation 0xC0000005`（换电位器才行），所以“放一个占位再让 Multisim 换库件”这条路走不通。
2. **`build.sync_refdes()` 会崩**：它和“把克隆电阻的模板改成电压源”同时存在时，Multisim 界面一打开就崩；
   单独关掉任意一个都正常（二分验证过）。现在**不调 sync_refdes** —— 图上显示的位号由 `clone` 写入的
   `Output="&ASCR11"` 负责，网表名也正确，不需要它。
3. **COM `RunSimulation` 在本机不可靠**：连第三方库自带的示例电路都返回 `state=0`，不能拿它验证仿真。
   能用的只有 `OpenFile` / `ReportNetlist` / `GetCircuitImage`；**能否打开要看 GUI**（`guitest.py`）。
4. **自动布线器**在 207 级距下直接 `RuntimeError: 走不通：网络 a2 引脚 (55,42)`，放宽到 225 能通但走线绕 → 改手排。
5. **原生元件分横竖两种方向**：`R1/R4` 竖、`R2/R3/R6/R7` 横，`C1` 竖、`C3/C4` 横。
   之前一直 clone 竖的 `R1`，怎么摆都是竖排堆叠 —— 这就是“布线一团糟”的根因。
6. 克隆 `VCC` 电源件当信号源会把元件网络强行并到 VCC 网；克隆电阻再改 `CiaSpiceTmpltExprt` 才安全。
7. SPICE 导入件的坑（`.SUBCKT` 被压平、模板 `#N` 槽、VCC/VEE 网络名桩、`+` 续行等）见
   `docs/multisim元件库调研.md` 与 git 历史；结论是**导入件不适合仿真**，所以 filter_8th 改用原生件重建。

## TODO

- [ ] 把 `build_f8.py` 的模板（原生元件 + 手排布线）推广到 `filter_9th` / `preamp` / `summer` /
      `poweramp` / `sinegen` / `system`（`system` 57 个元件、9 个运放，可能要分 2~3 行）；
- [ ] 在 Multisim 里跑验收：瞬态 5 ms（`V(in)`、`V(o1)`、`V(o4)`，应为 2 Vpp @1 kHz）、
      AC 10 Hz–1 MHz（`V(o4)`，−3 dB @ ≈2 kHz、4 kHz ≈ −48 dB）；
- [ ] `docs/课程设计报告.docx` 换上新的原理图截图；
- [ ] 电位器（前置输入 10 k、功放输入 10 k、振荡器输出 10 k）尚未画进原理图；
- [ ] 8 阶 / 9 阶二选一：按 E24/E12 标称值做容差敏感度分析。

## 常用脚本速查

> COM/GUI 自动化只认 ASCII 路径，中文路径会崩：脚本副本放
> `C:\Users\ZZT19\AppData\Local\Temp\ms_work\` 下跑，要处理的 `.ms14` 也先拷成英文名。

| 脚本 | 用途 |
|---|---|
| `tools/ms14xml/build_f8.py <out.ms14> [级数] [opts]` | 生成 filter_8th（原生件 + 手排布线）；`opts`: `ascii` 打草图、`sync` 调 sync_refdes（会崩，别用） |
| `tools/ms14xml/guitest.py <ms14>` | 起 Multisim GUI 并枚举窗口标题，判断能不能打开 |
| `probe.ps1 -f <ms14> -out log.txt` | COM 打开 + 导出网表（逐网核对） |
| `getimage.ps1 -ms14 a.ms14 -png a.png` | 导出原理图 PNG |
| `tools/ms14xml/render_ascii.py <x.xml>` | 把解压后的 XML 画成 ASCII 草图 |
| `tools/ms14xml/cw.exe d/c`（`cw.cpp`+`db.def`） | `.ms14`（压缩 XML）解压 / 回压；`mslib.py` 是读写库 |
| `python/build_cir.py` → `tools/ms14xml/run_all_imports.py` | 生成 `.cir` 并让 Multisim 导入成 `.ms14`（导入版流程，留档用） |


