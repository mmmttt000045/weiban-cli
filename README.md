# 新生安全教育

高校 **新生安全教育**、**安全微伴**、**麦课**（[weiban.mycourse.cn](https://weiban.mycourse.cn)）相关接口与浏览器自动化的命令行研究工具。**已适配 2026 最新版**：课程列表与完课请求、考试接口、验证码处理，以及 DeepSeek V4（`deepseek-v4-flash` / `deepseek-v4-pro`）题目检索。

常见相关名称还包括：大学安全教育、安全课程学习、专题学习、安全微课。

> 搜「新生安全教育」「安全微伴」「麦课 安全教育」「2026 新生安全教育」时，本仓库针对的是 weiban.mycourse.cn 这一站点，不是其他网课平台。

## 免责声明

**使用本软件前请仔细阅读本声明。下载、安装、运行、修改或分发本软件，表示你已经知悉本项目的性质、风险及以下使用要求。**

1. **非官方项目。** 本项目与麦课、安全微伴、各高校及迎新系统均无关联，未获其授权，也不代表任何学校或平台。
2. **项目用途与使用边界。** 本项目用于研究浏览器自动化、HTTP API 调用及相关软件技术。使用者不得利用本项目违反学校教学管理要求、平台服务协议或适用法律法规。对于必须由本人完成、观看、作答或达到规定学习时长的课程，应按照学校和平台要求本人完成。安全教育涉及国家安全、消防、防诈骗、实验室安全等内容，与人身和财产安全有关，不应把程序调用结果当成已经掌握。
3. **遵守学校规定、平台规则和法律。** 使用本软件前，应自行确认其行为符合所在学校的教学管理规定、平台用户协议以及适用的法律法规。
4. **不得用于代学、代考、刷分等违规服务。** 不得利用本项目为他人提供违反学校规定、平台规则或法律法规的代学、代考或代为完成学习任务等服务。软件本身的使用、修改与分发仍适用 [木兰宽松许可证第2版](LICENSE)（Mulan PSL v2）。许可证允许复制、使用、修改和分发软件；这不等于允许利用本项目经营或实施违规代学。
5. **不得绕过技术、安全和教学管理措施。** 使用者不得利用本项目绕过验证码、访问控制、学习时长校验、频率限制、考试限制或其他安全与教学管理措施。平台接口、验证方式和规则可能随时调整，本项目不保证兼容性、可用性或任何学习、考试结果。
6. **账号授权与个人信息保护。** 仅使用本人有权使用的账号和凭据。不得未经授权登录、控制、保存或使用他人的账号、密码、Token、Cookie 或其他身份凭据，不得收集、出售、共享他人的个人信息。不要把 `config.toml`、`.session.json`、`运行日志.txt`、Chrome 用户目录提交到 Git、发到群里或交给陌生人。
7. **风险自担。** 使用者应对其使用本软件的方式及由此产生的后果承担相应责任，包括但不限于课程进度、考试成绩、账号状态以及可能产生的校纪校规、平台规则或法律责任。**在适用法律允许的最大范围内**，作者与贡献者不对因使用或无法使用本软件造成的损失承担责任；依法不得排除或限制的责任除外。
8. **软件按现状提供。** 本软件不附带任何明示或默示担保。接口可能变更，程序可能失效或与预期不符。完整条款见 [LICENSE](LICENSE) 中的 Mulan PSL v2。

如果你不同意以上内容，请不要下载、安装、运行、修改或分发本软件。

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

课程流程之后调用考试接口：

```bash
python main.py --exam
```

只调用考试相关接口：

```bash
python main.py --exam-only
```

本地题库未命中时，可通过 DeepSeek 检索备选答案（需在 `config.toml` 或环境变量里配置密钥）：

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

不填 `[[account]]` 时，仍然弹出 Chrome 登录，但会使用文件里的 `[settings]` 和 `[ai]`。填了学校和本人账号/Token 则按配置登录；配置多个账号时，每个账号都必须是你有权使用的。`config.toml` 已加入 `.gitignore`，不要提交。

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
| `--exam` | 关 | 课程流程之后调用考试接口 |
| `--exam-only` | 关 | 只调用考试接口，不处理课程学习 |
| `--exam-mode` | `true` | `true` 常规 / `perfect` 未达目标分则再次调用 / `force` 忽略已完成状态 |
| `--random-answer` | 开 | 题库未命中时是否随机选择选项；`--no-random-answer` 改为终端输入 |
| `--video-speed` | `1` | 视频课等待时间按「时长 / 该值」计算；`0` 只按 `--interval` |
| `--debug` | 关 | 输出接口调试日志 |
| `--ai` | 关 | 题库未命中时用 DeepSeek 检索备选答案 |
| `--ai-model` | `deepseek-v4-flash` | 也可 `deepseek-v4-pro` |

示例：将请求间隔调整为 60～80 秒。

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
4. 调用客户端遍历项目、分类与课程列表。
5. 按 `--interval` 与随机偏差等待后，再请求完课接口。
6. 加了 `--exam` 时先同步本地题库，再按题库或配置的检索方式提交选项。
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
可检查网络、登录态和 `--interval` 等请求参数。若网页上该课需要验证码，先在官网按平台要求处理后再运行脚本。

**学校是从迎新系统跳转登录的**  
在弹出的 Chrome 里按学校自己的方式登录即可。脚本只认登录成功后的浏览器存储，不替你填账号密码。

## 参考项目

实现过程中参考了这些开源项目：

| 项目 | 参考内容 |
| --- | --- |
| [hangone/WeBan](https://github.com/hangone/WeBan) | 安全微伴学习、完课、考试、验证码与题库同步 |
| [laorange/ScriptForSafetyEducation](https://github.com/laorange/ScriptForSafetyEducation) | 早期 Selenium 图形界面实现、仓库命名 |
| [Coaixy/weiban-tool](https://github.com/Coaixy/weiban-tool) | 安全微伴接口与学习流程 |
| [pooneyy/WeibanQuestionsBank](https://github.com/pooneyy/WeibanQuestionsBank) | 考试题库 |

## 许可证

[木兰宽松许可证第2版](LICENSE)（Mulan PSL v2）。该许可证允许复制、使用、修改和分发本软件；不限制软件本身的商业分发。这与上文「不得用于代学、代考等违规服务」并不矛盾：前者约束的是软件许可，后者约束的是违法或违规使用方式。
