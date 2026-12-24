# Agent 操作说明

先读 README.md。本目录是整理后的发布项目，不包含个人课程报告或本机绝对路径配置。

## 环境

仅 Windows；Multisim 14.3 COM 和 32 位 PowerShell 必须可用。Python >= 3.9。不要安装或绕过 Multisim 授权。COM 被沙箱拦截时按客户端权限机制申请执行。

## 生成与验证

1. 元件库三元组以本机库为准，不猜型号；JSON 不写坐标。
2. `python build.py spec.json 新输出.ms14`，检查替换映射、written 行及输出文件。
3. 有 nets 必须运行 `python netcheck.py 输出.ms14 spec.json`，要求 ok 为 true。
4. 对新布局导出整页预览，检查标签、接地和结果框；不以单元测试代替视觉验证。
5. 不强杀用户已有 Multisim，不覆盖用户修改中的文件，不改默认纸张尺寸。

## 图片导出

先询问用户选择原电路图或运行后图。若用户明确指定过，不重复询问。未指定 mode 的 MCP 调用只返回 needs_user_choice，不代表成功导出；必须将问题展示给用户。

- original：不仿真，隐藏测量探针历史结果框。
- simulated：读取真实样本，输出 PNG、独立 MS14 副本和 JSON。不要把旧显示值当作新结果，不编造结果。
- 使用新输出名；默认采样窗口 0.001 秒，不是全真值表或稳态保证。
- 不宣称支持未经验证的电流测量、频率分析或任意测试点自动接线。

## 实现注意

`base_clean.ms14` 为当前底板。保留模型属性的 LF/CR/TAB，不能用普通 XML 往返破坏 SPICE 文本。只替换开关占位，不直接 ReplaceComponent 芯片。COM 返回值先存入变量再处理。

修改后执行 `python -m unittest discover -s . -p "test*.py" -v`。涉及 COM / 布线 / 显示的变更另外做实际验证；同步 README 的行为说明。Word 插图会保存文件，先备份。
