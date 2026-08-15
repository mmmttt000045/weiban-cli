# 第三方说明

本仓库以 GPL-3.0 发布。根目录的学习能力来自下列第三方项目，使用时请同时遵守其许可证。

## hangone/WeBan

- 来源：<https://github.com/hangone/WeBan>
- 快照位置：`vendor/WeBan/`
- 上游版本：3.9.7（以 `vendor/WeBan/pyproject.toml` 为准）
- 许可证：GPL-3.0（见 `vendor/WeBan/LICENSE`）

本仓库的命令行入口只负责浏览器登录和会话保存，课程遍历、完课、验证码处理由这份源码完成。

更新这份快照时，请保留其 `LICENSE` 与版权声明，并同步修改本文件中的版本号。

## laorange/ScriptForSafetyEducation

- 来源：<https://github.com/laorange/ScriptForSafetyEducation>
- 许可证：GPL-3.0

原项目是基于 Selenium + PySide6 的图形界面刷课工具。当前仓库已重写为命令行程序，不再包含其界面与浏览器点课逻辑，仅沿用仓库名称与同一目标站点。
