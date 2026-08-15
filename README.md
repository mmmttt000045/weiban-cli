# ScriptForSafetyEducation

面向「安全微伴 / 麦课」（[weiban.mycourse.cn](https://weiban.mycourse.cn)）的命令行刷课脚本。

在弹出的 Chrome 里登录一次，脚本会把会话写到本地，然后自动完成未学课程。当前版本**只刷课，不自动考试**。

> 本仓库是 2026 年的重写版，不再使用原来的 PySide6 图形界面。学习接口基于 [hangone/WeBan](https://github.com/hangone/WeBan)。

## 声明

1. 仅供学习交流，请不要把它当成逃课工具，更不要商用。
2. 平台有学习时长和风控校验。间隔太短可能不计进度，也可能锁号。
3. 使用本程序造成的任何后果由使用者自行承担。
4. 不要把 `.session.json`、`运行日志.txt`、Chrome 用户目录提交到 Git 或发给别人。

## 环境

- Python 3.12 或 3.13
- 本机已安装 [Google Chrome](https://www.google.com/chrome/)
- 网络能访问 `weiban.mycourse.cn`

Selenium 4 会通过 Selenium Manager 自动准备 ChromeDriver，一般不用手下一份驱动。

## 安装

```bash
git clone <your-repo-url>
cd ScriptForSafetyEducation
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## 使用

```bash
python main.py
```

第一次运行会打开 Chrome，进入安全微伴登录页。选好学校、完成账号密码和验证码后，**不要关浏览器**，脚本检测到登录态会自动继续。

之后再运行会复用 `.session.json`。会话失效时加 `--relogin`：

```bash
python main.py --relogin
```

常用参数：

| 参数 | 默认 | 说明 |
| --- | --- | --- |
| `--interval` | `30` | 每门课最少等待秒数 |
| `--bias` | `10` | 在最少秒数上额外随机 0～N 秒 |
| `--login-timeout` | `600` | 等待你在浏览器里登录的秒数 |
| `--relogin` | 关 | 忽略本地会话，重新打开浏览器登录 |

示例：每门课大约等 60～80 秒，更接近正常看课时间。

```bash
python main.py --interval 60 --bias 20
```

查看全部参数：

```bash
python main.py -h
```

## 工作流程

1. 用独立 Chrome 配置目录打开登录页（不会动你日常用的 Chrome 配置）。
2. 从页面 `localStorage` / `sessionStorage` 取出 `token`、`userId`、`tenantCode`。
3. 把会话写到项目根目录的 `.session.json`。
4. 交给 vendored 的 `WeBanClient` 遍历项目 → 分类 → 未完成课程。
5. 每门课等待 `--interval` + 随机偏差后再请求完课。
6. 日志同时打到终端和本地的 `运行日志.txt`（该文件已被 git 忽略）。

## 项目结构

```text
.
├── main.py              # 命令行入口：登录、会话、调用学习
├── requirements.txt     # 运行依赖
├── LICENSE              # GPL-3.0
├── NOTICE.md            # 第三方来源与许可证说明
└── vendor/WeBan/        # hangone/WeBan 源码快照（GPL-3.0）
```

本地运行后还会出现这些**不要提交**的文件：

- `.session.json`：登录令牌
- `.chrome-profile/`：脚本专用的 Chrome 用户目录
- `运行日志.txt`：运行日志，可能含姓名、学校

## 常见问题

**Chrome 没弹出来 / 驱动报错**  
确认已经安装 Chrome，而不是只有 Chromium 或只装了 Firefox。再试一次；第一次拉驱动可能比较慢。

**提示会话失效**  

```bash
python main.py --relogin
```

**课程完成失败、进度不动**  
先把 `--interval` 加大。如果网页上这门课弹出验证码，去官网手动完成一门后再跑脚本。

**要自动考试怎么办**  
这个入口不做考试。需要考试时请使用上游 [hangone/WeBan](https://github.com/hangone/WeBan)。

**学校是从迎新系统跳转登录的**  
在弹出的 Chrome 里按学校自己的方式登录即可。脚本只认登录成功后的浏览器存储，不替你填账号密码。

## 致谢

- [hangone/WeBan](https://github.com/hangone/WeBan)：课程学习与完课接口实现
- [laorange/ScriptForSafetyEducation](https://github.com/laorange/ScriptForSafetyEducation)：原仓库名称与早期 Selenium 图形界面版本

第三方代码的许可证与来源见 [NOTICE.md](NOTICE.md)。

## 许可证

[GPL-3.0](LICENSE)
