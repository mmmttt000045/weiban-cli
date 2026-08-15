# 新生安全教育

高校 **新生安全教育**、**安全微伴**、**麦课**（[weiban.mycourse.cn](https://weiban.mycourse.cn)）命令行工具。**已适配 2026 最新版**：课程学习、完课、考试、验证码，以及 DeepSeek V4（`deepseek-v4-flash` / `deepseek-v4-pro`）搜题。

用 Chrome 登录一次后，可自动完成未学课程；需要时再考试。常见叫法还包括：大学安全教育、安全课程学习、专题学习、安全微课。

> 搜「新生安全教育」「安全微伴刷课」「麦课 安全教育」「2026 新生安全教育」时，本仓库指的就是这个站点上的课程，不是别的网课平台。

## 免责声明

**请先读完再使用。继续运行即视为你已阅读、理解并同意下列全部内容。**

1. **本项目不是官方工具。** 与麦课、安全微伴、各高校、迎新系统均无任何关联，未获授权，也不代表任何学校或平台。
2. **仅供编程学习与接口研究。** 不得将本程序当作逃课、代学、刷分工具，不得用于完成学校规定的必修安全教育以规避本人学习义务。
3. **禁止商用。** 不得出售、代刷、接单、投放广告引流，或向他人提供有偿服务。
4. **使用后果由你本人全部承担。** 包括但不限于：学习进度不计、考试成绩无效、账号被锁定或封禁、学籍或评奖评优受影响、违反学校纪律或平台用户协议、民事或行政责任。作者与贡献者不对任何直接或间接损失负责。
5. **平台有学习时长校验和风控。** 间隔过短、并发过高、频繁重登，都可能导致不计进度、弹验证码或锁号。本程序不保证能完成课程，不保证考试分数，不保证不被检测。
6. **软件按现状提供，不作任何担保。** 接口随时可能变更，脚本可能失效或行为与预期不符。详见 [木兰宽松许可证第2版](LICENSE)。
7. **安全教育课应当由学生本人认真学习。** 涉及国家安全、消防、防诈骗、实验室安全等内容，与你的人身和财产安全有关。不要把自动化完成当成已经掌握。
8. **保护个人隐私。** 不要把 `config.toml`、`.session.json`、`运行日志.txt`、Chrome 用户目录提交到 Git、发到群里或交给陌生人。其中可能有姓名、学号、学校和登录令牌。

如果你不同意以上任何一条，请立即停止使用并删除本软件。

## 适用课程

登录 [安全微伴](https://weiban.mycourse.cn) 后，常见项目包括：

| 类型 | 说明 | 入口 |
| --- | --- | --- |
| 新生安全教育 | 入学必修，本仓库主要面向这类课 | `projectType=pre` |
| 安全课程学习 | 在校期间的常规安全课 | `projectType=normal` |
| 专题学习 | 专题或活动课 | `projectType=special` |

学校从迎新系统跳转登录的，在弹出的 Chrome 里按学校要求登录即可。

## 环境

- Python 3.12 或 3.13
- 本机已安装 [Google Chrome](https://www.google.com/chrome/)
- 网络能访问 `weiban.mycourse.cn`

Selenium 4 会通过 Selenium Manager 自动准备 ChromeDriver，一般不用手下一份驱动。

## 安装

```bash
git clone https://github.com/mmmttt000045/weiban-cli.git
cd weiban-cli
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

也可以 `pip install -e .`，之后直接用 `weiban` 命令。

## 使用

```bash
python main.py
```

或：

```bash
PYTHONPATH=src python -m cli
```

第一次运行会打开 Chrome，进入安全微伴登录页。选好学校、完成账号密码和验证码后，**不要关浏览器**，脚本检测到登录态会自动继续。

之后再运行会复用 `.session.json`。会话失效时加 `--relogin`：

```bash
python main.py --relogin
```

学完后再考试：

```bash
python main.py --exam
```

只考试：

```bash
python main.py --exam-only
```

题库没有的题用 DeepSeek 搜（需在 `config.toml` 或环境变量里配置密钥）：

```bash
export DEEPSEEK_API_KEY=sk-...
python main.py --exam --ai
```

默认模型是 `deepseek-v4-flash`。更难的题可换成 Pro：

```bash
python main.py --exam --ai --ai-model deepseek-v4-pro
```

## 配置文件

把 `config.example.toml` 复制为 `config.toml` 后，学习和考试参数、浏览器路径、CDP、AI 搜题都可以写在文件里。命令行参数会覆盖文件里的同名项。

```bash
cp config.example.toml config.toml
```

不填 `[[account]]` 时，仍然弹出 Chrome 登录，但会使用文件里的 `[settings]` 和 `[ai]`。填了学校和账号/Token 则按配置登录，支持多个账号。`config.toml` 已加入 `.gitignore`，不要提交。

`[ai]` 默认对接 [DeepSeek 官方 API](https://api-docs.deepseek.com/)：`https://api.deepseek.com`，模型 `deepseek-v4-flash`（快）或 `deepseek-v4-pro`。旧名 `deepseek-chat` / `deepseek-reasoner` 已于 2026-07-24 下线，配置里若还写旧名会自动替换。考试搜题默认关闭思考模式，只要 JSON 答案。

指定别的路径：

```bash
python main.py --config /path/to/config.toml
```

常用参数：

| 参数 | 默认 | 说明 |
| --- | --- | --- |
| `--interval` | `30` | 每门课最少等待秒数 |
| `--bias` | `10` | 在最少秒数上额外随机 0～N 秒 |
| `--login-timeout` | `600` | 等待你在浏览器里登录的秒数 |
| `--relogin` | 关 | 忽略本地会话，重新打开浏览器登录 |
| `--exam` | 关 | 学完后自动考试 |
| `--exam-only` | 关 | 只考试，不刷课 |
| `--exam-mode` | `true` | `true` 正常 / `perfect` 追求满分 / `force` 强制重考 |
| `--random-answer` | 开 | 题库未命中时随机作答；`--no-random-answer` 改为手动输入 |
| `--video-speed` | `1` | 视频课按「时长 / 倍速」等待；`0` 只按 `--interval` |
| `--debug` | 关 | 输出接口调试日志 |
| `--ai` | 关 | 题库未命中时用 DeepSeek 搜题 |
| `--ai-model` | `deepseek-v4-flash` | 也可 `deepseek-v4-pro` |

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
2. 从页面存储取出 `token`、`userId`、`tenantCode`。
3. 把会话写到当前目录的 `.session.json`。
4. 调用 `WeBanClient` 遍历项目 → 分类 → 未完成课程。
5. 每门课等待 `--interval` + 随机偏差后再请求完课。
6. 加了 `--exam` 时先同步题库，再按题库答题。
7. 日志同时打到终端和本地的 `运行日志.txt`（该文件已被 git 忽略）。

## 项目结构

```text
.
├── main.py                 # 仓库根目录入口
├── pyproject.toml          # 包信息与依赖
├── requirements.txt
├── LICENSE                 # 木兰宽松许可证第2版
├── config.example.toml     # 配置模板，复制为 config.toml 使用
└── src/
    ├── cli.py              # 命令行参数与任务编排
    ├── session.py          # Chrome 登录、会话读写
    ├── client.py           # 学习 / 考试流程
    ├── api.py              # 安全微伴 HTTP 接口
    ├── captcha.py          # 验证码识别
    ├── paths.py            # 题库、模型、日志路径
    └── data/
        ├── answer.json     # 内置题库
        └── captcha_model.onnx
```

本地运行后还会出现这些**不要提交**的文件：

- `.session.json`：登录令牌
- `.chrome-profile/`：脚本专用的 Chrome 用户目录
- `运行日志.txt`：运行日志，可能含姓名、学校
- `data/answer.json`：同步后写在工作目录的题库副本
- `config.toml`：本地配置，可能含账号、密码、Token、API Key

## 常见问题

**Chrome 没弹出来 / 驱动报错**  
确认已经安装 Chrome，而不是只有 Chromium 或只装了 Firefox。再试一次；第一次拉驱动可能比较慢。

**提示会话失效**

```bash
python main.py --relogin
```

**课程完成失败、进度不动**  
先把 `--interval` 加大。如果网页上这门课弹出验证码，去官网手动完成一门后再跑脚本。

**学校是从迎新系统跳转登录的**  
在弹出的 Chrome 里按学校自己的方式登录即可。脚本只认登录成功后的浏览器存储，不替你填账号密码。

## 参考项目

实现过程中参考了这些开源项目：

| 项目 | 参考内容 |
| --- | --- |
| [hangone/WeBan](https://github.com/hangone/WeBan) | 安全微伴学习、完课、考试、验证码与题库同步 |
| [laorange/ScriptForSafetyEducation](https://github.com/laorange/ScriptForSafetyEducation) | 早期 Selenium 图形界面刷课实现、仓库命名 |
| [Coaixy/weiban-tool](https://github.com/Coaixy/weiban-tool) | 安全微伴接口与刷课流程 |
| [pooneyy/WeibanQuestionsBank](https://github.com/pooneyy/WeibanQuestionsBank) | 考试题库 |

## 许可证

[木兰宽松许可证第2版](LICENSE)（Mulan PSL v2）
