# vendor

这里放不通过 PyPI 安装、直接随仓库发布的第三方源码。

| 目录 | 上游 | 许可证 | 本仓库怎么用 |
| --- | --- | --- | --- |
| [WeBan](WeBan/) | [hangone/WeBan](https://github.com/hangone/WeBan) | GPL-3.0 | `main.py` 把它加进 `sys.path`，再 `from client import WeBanClient` |

不要在这里改业务逻辑来修本仓库的问题。能在 `main.py` 里包一层就包一层；必须改上游时，记下改动并准备回馈或重新同步。
