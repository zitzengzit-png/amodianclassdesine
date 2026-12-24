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
python fig_modules.py     # 每个模块的原理图(schemdraw) + 与 SciPy 巴特沃斯原型对照
python oscillator.py      # 振荡器环路增益 + 瞬态(频率/幅度/THD)
python system_sim.py      # 滤波测试表 + 1k/4k 瞬态频谱 + 整机幅频
python build_cir.py       # 生成 sim/cir/*.cir
python make_report.py     # 生成 docs/课程设计报告.docx
```

仿真工具链：numpy/scipy（改进节点法 MNA + `scipy.signal` 原型对照）、schemdraw（原理图）、
matplotlib（曲线）。逐模块「原理图 + 性能」清单见 `docs/模块性能汇总.md`
（原理图 `docs/figs/fig_*_sch.png`，性能 `docs/figs/fig_*_bode.png` / `fig_*_transient.png` /
`fig_*_wave.png`，交叉验证 `fig_filter_scipy.png`：8 阶最大偏差 0.03 dB、9 阶 0.68 dB）。
本机装不上 ngspice（SourceForge/conda 的二进制被 403 挡、PyPI 无带 DLL 的包），PySpice 只能装
Python 层，故 SPICE 级数值由自写 MNA 求解，并用 SciPy 结果做独立校验。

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
   可解压/回压；已用它重排元件坐标与导线（`relayout_f8d.py`（旧版，弃用）、
   `relayout_f8f.py`（现用）+ `mslib.py`（读写/变换工具））。
4. **排版现状**：`filter_8th.ms14` 已按教科书式 MFB 低通重排（见 `sim/preview/filter_8th.png`）
   —— 4 级一行（级距 207）、输入 R 与 R3 在主链上行、R_fb 在上（y=126）、C1 在运放上方（y=198）、
   C2 竖放下地（y=288 以下）、VCC/VEE 轨在 y=54 / 522、IN+ 就近接地、反馈/输出节点直角走线；
   折点 66→16、导线总长 8631，整机 1000×1000 图纸内，网表与原导入逐条一致。
   其余 6 张目前仍是“引脚修正后的 Multisim 导入原布局”，待按同一模板重排。
   重排要点（血泪）：导线连通性在 `.ms14` 里是显式 ID（link ↔ CODPinComp ↔ 结点），
   坐标只管“画得像不像”；**千万别给结点 / 虚拟连接器打 `Hidden="1"`** —— 隐藏的连接点
   会让 Multisim 一启动仿真就报错退出（渲染看不出来，只有跑仿真才炸）；
   结点 CODPinComp 自带一个 (27,-9) 左右的网络名偏移，把它置 0，那个 4×4 小红点就落到
   导线上看不见了；`GetCircuitImage` 只导出 0..1000 见方的图，所以整机必须摆进 1000×1000；
   电源/地的“虚拟连接器”符号（`CVirtualConnector`）要整体平移（有 root 矩阵改 root，
   没有就平移各子元素），不要隐藏。
5. **“检查 SPICE 网表”报错的三处导入器毛病**（`tools/ms14xml/fix_lines.py` + `spice_lines.py`
   + `fixsim.py` + `fixmdl.py` + `rawmdl.py`，流程 `cw d` → `fix_lines.py` →
   `fixsim.py --res --stub --raw` → `fixmdl.py --mdl --vtmpl --stub --nodrop --valsrc` →
   `rawmdl.py` → `cw c`）：
   - 导入器把 `.SUBCKT` 整段压成**一行**（换行全变空格），Multisim 检查网表时把正文当节点名读
     → `Duplicate subckt node name '3'` / `Illegal node name found ':'` / `'is=1e-8'`。
     `fix_lines.py` 按 SPICE 语句重新断行。**换行必须是“真换行符”**：`ET.write` 会把换行写成
     XML 实体 `&#10;`，Multisim 不解码它 → 网表里出现字面量 `5&#10`、`.SUBCKT 缺 .ENDS`，
     所以 `fixsim.py --raw` 最后一步把 `&#10;` 还原成裸换行（原生文件里模型文本就是裸换行）。
   - 电阻模板 `r%p %t1 %t2 #1 vres%p %v4?TEMP=#5…; .model vres%p r(%v6?TC1=#7…)` 展开后 Multisim
     一律报 `Too many arguments for function 'r'` / `Expected ')' in function r`，13 个电阻全部
     “will be ignored”。把可选槽改回原生件的 `1/27`（`fixsim.py --res`）**没用**；最终是把模板
     尾部砍掉，只留 `r%p %t1 %t2 #1`（`fixmdl.py --rtmpl`）→ 网表就是 `rr11 a1 a2 3.9k`。
   - `VCC`/`VEE` 被导入器做成了 4 个 1 脚“网络名桩”（脚名 `Dummy_VR_Pin`、无符号、无模板、
     无参数），Multisim 拿它当自家 VCC/VEE 电源件去展开 → `Unknown symbol '+' used in
     expression`（元素 `vvee`）。`fixmdl.py --stub` 把坐在轨道上的 2 个桩（x<100）改成真直
     流源（模板 `v%p %t1 0 dc #1`，12 / −12），地面上的 2 个桩原样留着。
     **坑 1**：模板里的 `%tN` 是**按端口名**查的（不是第 N 个脚），而导入器把桩脚的
     `CiPort LocalName` 留空、`PinName` 写成 `Dummy_VR_Pin` → 网表生成器报
     `模板需要名为"1"的端口, 元件"vcc"上没有此类端口`。改源的同时要把该脚的
     `CiPort@LocalName` 和 `PinName` 都改成 `1`。
     **坑 2**：每根轨有**两个**桩（轨上一个 + 地线一个）。地线那个如果不管，Multisim 仍会把它
     当 VCC 电源件展开成第二个源 → `Duplicate component name found 'vvcc'` +
     `Parallel voltage sources found: Vcc_1, Vcc`。`--stub` 给地线那个换成 1 TΩ 泄放模板
     （`r%p vcc %t1 1000000000000`，电学上等于没有）。
     **别删元件**（哪怕只是个桩）——`Elements` 里少一个 `CiComponent`，Multisim 直接打不开文件。
7. **运放模型文本必须在所有 ET 处理之后“原样写回”**：XML 属性规范化会把属性里的裸换行变成
   空格，所以任何一次 ElementTree 读→写都会把 `.SUBCKT` 文本压平；压平后再想拆行就会把 `*`
   注释粘到上一条卡上（`.MODEL MDTH D … CJO=10F * INPUT STAGE` → `Invalid parameter name '*|'`
   / `Invalid expression 'mdth'`，所有二极管 `Unknown component parameter 'mdth'`）。
   正确做法：`rawmdl.py` 在最后一步用导入原件（`f8_fresh`）里的原始文本按模型名整段替换回去
   （4 个运放统一用 `LM124A__OPAMP__1`，LM324A_2 / LM224_6 两份换成同名同内容的副本）。
8. **电压源模板里的 `+` 续行**：导入器的源模板是一行里夹着 SPICE 的 `+` 续行（`v%p %t1 %t2
   dc #1 ac #3 #5 + distof1 …`），Multisim 把 `+` 丢进表达式求值器 → `Unable to interpret
   '+' in expression`（`vv1`/`vvcc`/`vvee`）。`fixmdl.py --vtmpl` 把模板改写成单行无 `+`
   （`v%p %t1 %t2 dc #1 ac #3`，正弦源保留 `sin(...)`）。
   另外导入器把 `.cir` 里的 `V1 in 0 AC 1` 的**参数**错填成了 12V（DC），`fixmdl.py --valsrc`
   改回 dc 0 / ac 1（图上左下角那个小标签跟着从 `12V` 变成 `AC 1`，其余图形逐像素不变）。
   但纯 AC 源在**瞬态/示波器**里等于 0（跑不出波形），所以最终用 `fixmdl.py --vsine`：把 V3
   那个 VACS 正弦源（1 Vpk / 1 kHz，ac 1）的参数整份拷给 V1，模板用单行正弦版
   `v%p %t1 %t2 dc 0 ac 1 sin(0 1 1000 0 0 0)（字面值，不用 #N；#N 的频率槽只是 1，会变 1 Hz）`。这样瞬态、示波器、AC 扫描都能出图。
10. **Multisim 把同名的 VCC / VEE 两个桩合并成一个 2 脚件**（Pin1=轨道、Pin2=地）。
    所以两个桩必须写**同一份 2 脚模板**、引脚名分别是 `1`（轨道）/`2`（地）：
    `v%p %t1 %t2 dc 12` / `v%p %t1 %t2 dc -12`。
    只给轨道桩写 1 脚模板 `v%p %t1 0 dc 12` 时，导出网表里变成
    `vVEE 0 3 dc 0 ac 1 sin(0 1 1000 0 0 0)`（节点取到地线脚 `0` 和不存在的网络 `3`，
    还套了 V1 的正弦模板）→ 运放 VS- 没有 −12 V，四级全哑，第一级当然没波。
11. **导出网表（文件 → 导出 → 网表）是真正的判据**：带 `*## Multisim Component X ##*` 注释，
    能看出仪器有没有接上（`XMM1 XMM1_OPEN_1 XMM1_OPEN_2` = 万用表两端悬空、示波器干脆不出现），
    也能看到每个元件的模板展开结果（`vV1 in 0 dc 0 ac 1 sin(0 1 1000 0 0 0)`、`rR11 in a1 7800`、
    `xLM324-XU1_A b1 0 o1 vcc 3 LM124A__OPAMP__1`）。
12. 电位器（前置输入 10 k、功放输入 10 k、振荡器输出 10 k）未画进原理图（导入器不支持电位器符号），
    参数见报告。
13. `sim/课程设计仿真.ms14` 是作者手画的文氏桥（排版参考用）。

## TODO（待办）

### A. 原理图排版（最优先）
- [x] `sim/filter_8th.ms14` 重排完成（`tools/ms14xml/relayout_f8f.py` + `mslib.py`）：
      已看图验收 `sim/preview/filter_8th.png` —— 4 级一行、反馈在上、C2 下地、VCC/VEE 轨、
      IN+ 就近接地、标注不压线、无红点；折点 66→16、导线长 8631、网表逐条一致（0 diff）。
      重出流程：导入 `sim/cir/filter_8th.cir` → `cw d` → `python relayout_f8f.py in.xml out.xml`
      → `cw c` → `verify2.ps1` 比对网表 → `getimage.ps1` 导 PNG。
- [ ] 把同一套模板推广到其余 6 张（现在仍是“引脚修正后的 Multisim 导入原布局”）：
      - [ ] `filter_9th.ms14`：第 1 级是 RC + 电压跟随器（R 8.2k→ n0、C 10n→地、运放跟随），
            后面 4 级 MFB 与 8 阶相同（R_in 7.5/6.2/3.3/1.2 k，R3 3.9/3.0/2.4/750，
            C2 22/33/82/680 n，C1 10 n）；
      - [ ] `preamp.ms14`：3 级反相放大（Rin 2 k、Rf 13.4 k、Cin 22 µF）+ 输入电位器位；
      - [ ] `summer.ms14`：1 个运放 + 3 个 10 k（两路输入、一路反馈）；
      - [ ] `poweramp.ms14`：LM324 同相 ×20 + BD139/BD140 + 2×1N4148 + 偏置电阻 + 8 Ω；
      - [ ] `sinegen.ms14`：可直接照 `sim/课程设计仿真.ms14` 的手绘布局摆（R 3.9 k、C 10 n、
            二极管限幅、输出跟随器）；
      - [ ] `system.ms14`：57 个元件 / 9 个运放，按 语音→前置(3 级)→求和→8 阶滤波(4 级)→功放→8 Ω
            排成 1 行（电源轨/地同上），或分 2~3 行（若一行太长）。
- [ ] 每次重排后必须做的校验（已写好流程）：
      1) `cw c` 回压 → `verify2.ps1` 打开 → `ReportNetlist` 与重排前逐条比对（应完全相同）；
      2) `getimage.ps1` 导出 PNG 到 `sim/preview/`，肉眼看排版；
      3) 看 `render_ascii.py` 的 ASCII 草图/统计（折点数、导线总长）。
- [x] “教科书式”MFB 图形：`relayout_f8f.py` 已把 4 级的 R/C 统一成 水平 R_in/R3/R_fb/C1 +
      竖直 C2（`mslib.rotate_comp` 改 Transformer 矩阵 + 引脚坐标，网表不变）。

### B. 原理图功能补全（可选）
- [ ] 电位器符号：前置输入 10 k（0~300×）、功放输入 10 k（0~20×）、振荡器输出 10 k（0~7.6 Vpp）
      —— 导入器不支持电位器，可试用 COM `ReplaceComponent` 把某电阻换成库里的电位器，
      或改 .cir/.ms14 手工插入。
- [ ] 语音输入模块原理图（驻极体话筒 + 10 k 偏置 + 1 µF 耦合 + 10 k 串阻；跳线选择动圈/手机音频）。
- [ ] 测试点标注 Uo1~Uo6（可用网络标签/文字）。

### C. 文档 / 仿真
- [ ] `docs/课程设计报告.docx` 里“Multisim 原理图”一节补上新排版后的截图（`sim/preview/*.png`）。
- [ ] 8 阶 / 9 阶二选一：按实际焊接（E24/E12 标称值、电容组合）做容差敏感度分析（±5%/±10%）。
- [ ] 若时间允许：补功放瞬态（THD、最大不失真功率）、前置 + 叠加 + 滤波 + 功放的整机瞬态联调图。

## 给下一个会话的提示词（可直接复制）

```
这是一个模拟电子技术课程设计项目，工作目录 D:\模电课程设计，git 仓库已推到
https://github.com/zitzengzit-png/amodianclassdesine 。先读 README.md（有指标、目录、
已知的坑、TODO）。

目前状态：
1) Python 仿真是完整的（python/ 下 filters.py / ac_study.py / oscillator.py / system_sim.py），
   指标全部满足（8 阶 4 kHz 衰减 -48.5 dB，9 阶 -54.6 dB）。
2) Multisim 原理图 7 张在 sim/（filter_8th/filter_9th/preamp/summer/poweramp/sinegen/system）。
   注意：Multisim 的 SPICE 导入器对“同型号多运放”会互相覆盖，所以每个运放用了不同的
   LM324 子型号（LM324/LM324D/LM324AD/LM324N/LM324AN/LM324A/LM324J/LM324M/LM324P），
   且不同子型号引脚顺序不同（LM324D/N/J/M = IN+,IN-,VS+,VS-,OUT；其余 = IN-,IN+,OUT,VS+,VS-），
   python/build_cir.py 的 fix_pin_order 已自动处理。
3) 排版：只有 sim/filter_8th.ms14 是按手绘风格重排过的（见 sim/preview/filter_8th.png）；
   其余 6 张还是 Multisim 导入的自动布局。
4) .ms14 是压缩 XML，tools/ms14xml/cw.cpp（cw.exe，调用 Database.dll 的 CCompressUtil）
   可解压(cw d)/回压(cw c)；relayout_f8d.py 是 filter_8th 的重排脚本（改坐标+重算导线折点，
   并会自动旋转竖放的无源件）；render_ascii.py 可以把 XML 画成 ASCII 草图。
   真正的看图请用 sim/preview/*.png（Multisim GetCircuitImage 导出的）。

请你：
- 先看 sim/preview/filter_8th.png，评价这个排版（元件是否重叠、标注压线、导线交叉/穿元件、
  电源轨和 VS 脚对齐、地符号位置、级间距），直接指出问题并按需要改 relayout_f8d.py 后重出 PNG。
- 满意后，把同一套模板（9 网格、反馈在上、C2 在下、VCC/VEE 轨、地就近、直角走线）
  应用到 filter_9th / preamp / summer / poweramp / sinegen / system（system 有 57 元件 9 运放）。
  每次重排后：cw c 回压 → 用 verify2.ps1 打开并 ReportNetlist 与重排前逐条比对（必须一致）→
  导出 PNG 到 sim/preview/ → 看图迭代。
- 完成后更新 README 的 TODO，commit 并 push。
```

## 重要：常用命令/脚本速查

> 脚本副本放在 `tools/ms14xml/`；实际运行时把它们复制到 `C:\Users\ZZT19\AppData\Local\Temp\ms_work\`
> （COM/GUI 自动化只认 ASCII 路径，中文路径会崩）。

- `python build_cir.py`（在 python/ 下）→ 生成 sim/cir/*.cir
- `python run_all_imports.py [名字...]`（在 ms_work）→ 调 Multisim 导入 .cir 并存成 sim/<名字>.ms14
  （必须等“导入网表进度”对话框消失后再 Ctrl+S，脚本已处理）
- `tools/ms14xml/cw.exe d x.ms14 x.xml` / `cw.exe c x.xml x.ms14`（压缩包里的 cw.exe 需自己按
  `cw.cpp` + `db.def` 用 MSVC x86 编译：`lib /def:db.def /machine:x86` + `cl /EHsc cw.cpp /link Database.lib /DELAYLOAD:Database.dll delayimp.lib`）
- `verify2.ps1 -dir <目录>` → 打开 ms14、EnumComponents、ReportNetlist
- `getimage.ps1 -ms14 a.ms14 -png a.png` → 导出原理图 PNG
- `relayout_f8f.py <in.xml> <out.xml>`（现用排版脚本，读 `mslib.py`）、
  `relayout_f8d.py <in.xml> <out.xml>`（旧版）、`render_ascii.py <x.xml>`、`run_cw.py`（带弹窗自动点掉）
- `mslib.py`：`.ms14` 解压 XML 的读写库（符号/引脚/连线/结点、绝对变换、平移/旋转/放标签）

