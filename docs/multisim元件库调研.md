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
下一步用它把上表的 `(group, family, model)` 逐个实测确认，再补 `build.py` 的模拟件角色。
