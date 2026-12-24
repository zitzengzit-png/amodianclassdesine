# Multisim 14.3 安装目录与元件库调研

（用 `MultisimInterface.MultisimApp.1` 的 `Path/VersionInfo` + 文件系统 + MSCOMP_S.PRD 字符串扫描得到）

## 目录

| 位置 | 内容 |
|---|---|
| `C:\Program Files (x86)\National Instruments\Circuit Design Suite 14.3\` | 安装根目录（`multisim.exe`、`Library*.dll`、`Database.dll`、`netan.dll` 等），COM `$app.Path` 指向这里的 `Multisim.exe` |
| `C:\ProgramData\National Instruments\Circuit Design Suite\14.3\database\MSCOMP_S.PRD` | **主元件库**，331 796 480 字节；`MSCOMP_S.ldb` 锁文件；`CPCOMP_S.PRJ` 工程库 |
| `%APPDATA%\National Instruments\Circuit Design Suite\14.3\database\UsrComp_S_ZZT19.usr` | 用户自建元件库（本机 987 KB） |
| `...\14.3\config\standard_ms_pro.ewcfg` | 界面/默认配置 |

## MSCOMP_S.PRD 的格式

文件头 `\x00\x01\x00\x00Standard Jet DB` → **Microsoft Jet/Access 数据库**。
用 32 位 PowerShell + `ADODB.Connection`（`Provider=Microsoft.Jet.OLEDB.4.0`）打开会报
`Not a valid password`（库带口令，试过 multisim/ni/ewb/National Instruments 等都不对）。
但文件未压缩，**可直接按字符串扫描**读出元件记录。

## 从库里读到的元件（组 / 族 / 型号）

扫描 PRD 里的元件记录 + 现有 `.ms14` 的 `CiaCollString`（组/族/型号/模型四元组）：

| 类别 | 组 group | 族 family | 型号 / 记录 |
|---|---|---|---|
| 电阻 | Basic | RESISTOR / RESISTOR_VIRTUAL | `RESISTOR_VIRTUAL`（描述 Resistor，Generic V6） |
| 电容 | Basic | CAPACITOR / CAPACITOR_VIRTUAL | `CAPACITOR_VIRTUAL` |
| 电位器 | Basic | POTENTIOMETER / POTENTIOMETER_VIRTUAL | `POTENTIOMETER_VIRTUAL`、`POTENTIOMETER_RATED` |
| 运放 | Analog | OPAMP | `LM324N` `LM324D` `LM324PW` `LM324A` `LM324M` `LM324J` `LM324PA`、`741` …（多厂家） |
| 直流电源 | Sources | POWER_SOURCES | `VDCP`（DC_POWER） |
| 正弦/交流源 | Sources | SIGNAL_VOLTAGE_SOURCES | `VACS`（AC_VOLTAGE，sin） |
| 地 | Sources | POWER_SOURCES | `GROUND` |

## 校验办法（不需要打开数据库）

Multisim COM 提供

```
ReplaceComponent(占位元件名, section, MultisimDB, group, family, model, variant)
```

型号三元组存在与否直接由 Multisim 自己判定（`tools/multisim-ms14-builder/msapi.ps1`
就是批量做这件事，然后 `netcheck.py` 用 Multisim 导出的网表逐网核对）。

## 实测结果（tools/ms14xml/probe_*.py|ps1|vbs + probe_result.txt）

做法：把 `base_clean.ms14` 的开关 `S1` 克隆成 `P1..Pn` 占位件（和 builder 一样，
清掉 `OrientationFlip`），再逐条 `ReplaceComponent`；每条用**独立** Multisim 实例 +
55 s 看门狗（`probe_run.py`），脚本另有 VBScript 版本（`probe_replace.vbs`，绕开 PowerShell
的 COM 封送）。

只有一条成功、其余全部**进程级崩溃**（不是脚本问题）：

| 三元组 | 结果 |
|---|---|
| `Basic / POTENTIOMETER / POTENTIOMETER_VIRTUAL` | ✅ 成功，返回 `[R1]`，`EnumComponents` 里出现 `R1` |
| `Basic / RESISTOR / RESISTOR_VIRTUAL` | ❌ 进程死 |
| `Basic / RESISTOR_VIRTUAL / RESISTOR_VIRTUAL` | ❌ 进程死 |
| `Basic / CAPACITOR / CAPACITOR_VIRTUAL` | ❌ 进程死 |
| `Analog / OPAMP / LM324N`（section A） | ❌ 进程死 |
| `Analog / OPAMP / LM324D`（section A） | ❌ 进程死 |
| `Sources / POWER_SOURCES / VDCP` | ❌ 进程死 |
| `Sources / SIGNAL_VOLTAGE_SOURCES / VACS` | ❌ 进程死 |
| `Sources / POWER_SOURCES / GROUND` | ❌ 进程死 |
| `Basic / RESISTOR / RESISTOR` | ❌ 进程死 |

用 builder 自带的 `build.py` 跑同一份三元组（`spec_r.json`）也得到同样的崩溃：

```
未经处理的异常: System.AccessViolationException: 尝试读取或写入受保护的内存
   在 System.Management.Automation.ComInterop.NativeMethods.VariantClear(IntPtr variant)
   ...
   ReplaceComponent(...)
```

**判断**：占位件是从 3 脚开关 `S1` 克隆的；电位器正好也是 3 脚 → 成功；
电阻/电容/电源 2 脚、运放 5 脚、地 1 脚 → `ReplaceComponent` 在 Multisim 内部崩。
下一步要做的是**按目标脚数造占位件**（用 `msedit` 的 `put_pin`/端口接口改克隆件的端口数，
或找 `base_clean` 里 1 脚 `GND`/`VCC` 之类），再重跑这批三元组。

三元组本身是从 PRD 的 "Part Miner" 记录读出来的（形如
`RS010000..Part Miner..RESISTOR..RESISTOR_VIRTUAL..Passive..Resistor, Fixed`），
所以 `RESISTOR / RESISTOR_VIRTUAL` 这组名字是对的。

## 官方 API 文档怎么说（本机 `Multisim.chm` 解出来的）

`hh.exe -decompile` 解包安装目录里的 `Multisim.chm`（5502 个页面），`ReplaceComponent.html`：

```
ReplaceComponent(componentName, sectionName, sourceDatabase As MultisimDB,
                 sourceGroup, sourceFamily, sourceName, modelName) As String
```

- `sectionName` 多段器件才填，否则 `""`；
- `sourceDatabase` 是枚举 `MultisimDB`，取值 `MultisimCorporateDB / MultisimMasterDB / MultisimUserDB`；
- 第 7 个参数是 **modelName**（不是 variant），空串 = 用默认型号；
- 文档备注：*"it is recommended that a component be replaced with another of the same type"*。

按文档把 `sourceDatabase` 依次传 0 / 1 / 2 重测电阻三元组：**三种都崩**（`probe_run2.py` +
`cands_db.txt`，日志 `probe_result.txt`），所以不是枚举值问题。

## 脚数占位件实验（mkplace.py）——脚数也不是原因

按脚数造了占位件：`P1` 克隆 `GND`（1 脚）、`P2/P3/P4` 克隆 `S1` 后改端口数成 2/3/5 脚，
再测：

| 占位件 | 三元组 | 结果 |
|---|---|---|
| P1 (1 脚) | Sources/POWER_SOURCES/GROUND | ❌ 崩 |
| P2 (2 脚) | Basic/RESISTOR/RESISTOR_VIRTUAL | ❌ 崩 |
| P3 (3 脚) | Basic/POTENTIOMETER/POTENTIOMETER_VIRTUAL | ✅ 成功（`[R1]`） |
| P3 (3 脚) | Basic/RESISTOR/RESISTOR_VIRTUAL | ❌ 崩 |
| P4 (5 脚, section A) | Analog/OPAMP/LM324N | ❌ 崩 |

所以**不是占位件脚数**：同样是 3 脚占位件，换电位器成功、换电阻就崩。
再从 PRD 的 Part Miner 表核对名字（`miner.py`）：

```
Part Miner||RESISTOR||RESISTOR_VIRTUAL
Part Miner||CAPACITOR||CAPACITOR_VIRTUAL
Part Miner||POTENTIOMETER||POTENTIOMETER_VIRTUAL
```

名字和电位器是同构的，也都对 → 结论：**这个 Multisim 14.3 的 `ReplaceComponent` 对
R/C/运放/电源这些“非开关类”器件不可靠（进程内越界），只有少数器件（如电位器）能换成功**。

## 下一步：绕开 ReplaceComponent

改走“**克隆原生元件**”路线：`sim/课程设计仿真.ms14` 是作者手画的**原生**图纸，里面有真正的
R、C、LM324D、VCC/VEE、GND（属性/模板/符号都是 Multisim 自己写的，不用替换）。
做法：以它（或 `base_clean.ms14`）为底板，用 `msedit` 在同文件内克隆这些原生元件、
改数值（电阻/电容的 `parameters[1]`），再调 builder 的 `wire_net/wire_all`
（`wire_templates.xml` 是原生连线结构）布线与连通，最后 `netcheck.py` 逐网核对。

## 原生图纸 `sim/课程设计仿真.ms14` 的元件清单（`wien_info.py` / `wien_info2.py`）

文件共 19 个元件（`Elements` 100 个子项），可直接克隆的原生件：

| 元件 | 脚 | 脚名 | SPICE 模板 | 参数/模型 |
|---|---|---|---|---|
| `U1..U4` LM324 | 5 | `1IN+ 1IN- VS+ VS- 1OUT` | `x%p_a %t1IN+ %t1IN- %tVS+ %tVS- %t1OUT %m` | 模型 `LM224_6__OPAMP__1`（CiID 239935584） |
| `R1..R7` 电阻 | 2 | `2, 1` | `r%p %t1 %t2 #1 vres%p %v4?TEMP=#5%v:%v;  .model vres%p r(%v6?TC1=#7%v:%v; …)` | `parameters` 12 槽，**5/11 槽 = 27**（TEMP/TNOM），`doubles` 空 |
| `C1..C4` 电容 | 2 | `2, 1` | `c%p %t1 %t2 #1 %v4?IC=#5%v:%v;` | `parameters` = `0, 10n, 0, 0, 0, 0.0`，末位 indicator 0 |
| `VCC` / `VEE` 电源 | 1 | `VCC` | `VCC%p  %tVCC 0 dc #0` | 参数 `12.0` / `-12.0` |
| 地（名字是 `0`）×4 | 1 | `1` | （无模板，符号件） | — |
| `D1/D2` 二极管 | 2 | `A, K` | `d%p %tA %tK %m` | 模型 `1N4007__DIODE__1` |
| `R5` 电位器 | 3 | `1, 2, 3` | 交互式模板 | 参数 `0,0,0,5` |
| `XSC1` 示波器 | 6 | `1..6` | — | 仪器 |

注意两点：
1. 原生电阻的模板**也带** `.model vres%p r(...)` 尾巴，但参数槽是 `27`（不是导入器的全 0）——
   这台 Multisim 对“原生件”是认这个模板的；
2. 原生文件里没有正弦源：输入源打算克隆 `VCC`（1 脚，脚名 `VCC`）后把模板改成
   `V%p %tVCC 0 dc 0 ac 1 sin(0 1 1000 0 0 0)`（1 kHz / 2 Vpp + AC 1）。

下一步：写 `build_f8.py`——以该文件为底板，删掉原元件（保留两个 CiModel），
克隆 13 个电阻 / 8 个电容 / 4 个运放 / VCC / VEE / 若干地 / 1 个正弦源，
改名 + 设值 + 摆放，再用 builder 的 `route`/`wire_all` 走线，`netcheck.py` 逐网核对。

## 第一版：用原生件重建 `sim/filter_8th.ms14`（`tools/ms14xml/build_f8.py`）

做法（`python build_f8.py out.ms14 [级数]`）：

1. 底板 = `sim/课程设计仿真.ms14`（保留它带来的 `LM224_6__OPAMP__1` 模型）；
2. `msedit.Circuit.clone` 克隆原生件：`R1`→13 个电阻、`C3`→8 个电容、`VCC`/`VEE` 电源、
   原生地符号→`GND1..4`、4 个原生 LM324 沿用 `U1..U4`；只改 `parameters[1]` 设数值；
3. 输入源：**克隆一个电阻**再把它自己的 SPICE 模板改成
   `v%p %t1 %t2 dc 0 ac 1 sin(0 1 1000 0 0 0)`（不能克隆 `VCC` —— 那是电源件，会把
   所连网络强行并进 VCC 网，第一次试就是这样把 `in` 并到 VCC 上的）；
4. 摆位（4 级一排，X0=50、级距 225；R1/R3/R2 在左、C1 在右上、C2 在下、运放在中）；
5. `build.wire_all(c, nets)` 用 builder 的路由器生成原生导线 + 结点
   （nets 用 `"a1": ["R11.2","R12.2","R13.1","C12.1"]` 这种引脚列表）；
6. `build.sync_refdes(c)` 同步位号，`ms14.encode` 输出。

第一版已生成并被 Multisim 打开，`ReportNetlist` 核对（文本）：

| 报告网络 | 引脚 | 对应 |
|---|---|---|
| 17 | `V1.1, R11.1` | in ✓（已不再并到 VCC） |
| 16 | `R11.2, R12.2, R13.1, C12.1` | a1 ✓ |
| 10 | `C11.1, R13.2, U1A.1IN-` | b1 ✓ |
| 9 | `C11.2, R12.1, U1A.1OUT, R21.1` | o1 ✓ |
| 17/12/4 … | 同构 a2/b2/o2、a3/b3/o3、a19/o4 | ✓ |
| `VCC` | `VCC` + 4×`VS+` | ✓ |
| `VEE` | `VEE` + 4×`VS-` | ✓ |
| `0` | `V1.2, C12.2, C22.2, C32.2, C42.2, RL.2, 4×1IN+, GND1, GND2` | ✓ |

旧的导入件改名 `sim/filter_8th_imported.ms14` 留档；`sim/filter_8th.ms14` 换成这一版，
预览图 `sim/preview/filter_8th.png` 由 Multisim `GetCircuitImage` 重新导出（2927×1037）。

## 手排布线（build_f8.py，2026-06-24）

自动布线器（`build.wire_all`）在级距 207 下会“走不通：网络 a2 引脚 (55,42)”，且出来的线绕。
改为手排：

- 放置用 `place_pin(comp, pin, x, y)`：先放到 (0,0) 读引脚偏移，再按目标坐标放，引脚就落在指定格点（9 的倍数会吸附）。
- 布线用 `c.wire_net(net, {(x,y):(pid,conn)}, links, junctions)`：`links` 每段是点列，**两端必须是引脚或结点**；`junctions` 是三岔点。自己保证直角、无穿越异网引脚。
- 版式（级距 207，S0=60）：输入行 216、反馈 R 行 216（x=S+117）、R3 315、A 行 288、C1 261、主行 468、VCC 轨 54、VEE 轨 585；C2 用 `rotate180` 让 pin1 朝右挂在 A 行，pin2 直接落到 GND（下 45）。
- 每级 2 个 GND 符号（C2 一个、1IN+ 一个），V1 和 RL 各一个，共 10 个 `GND1..GND10`。
- 不要调 `build.sync_refdes()`：与 V1 模板改动同时存在时 Multisim 打开即崩（GUI 复现）。显式 `Output="&ASCRxx"` 已由 clone 写好，不需要它。
- 验证：COM `OpenFile` + `ReportNetlist(true,0,f)` 逐网核对 + `tools/ms14xml/guitest.py` 直接起 GUI 看窗口标题，比 COM 可靠。
