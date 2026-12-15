<img align="right" src="skills/defense-ledger/assets/rabbit.jpg" width="150" alt="抱着笔记本电脑的 Defense Ledger 兔子">

# Defense Ledger — AI 网络安全与防御技能

[English](README.md) · [한국어](README.ko.md) · [日本語](README.ja.md) · [下载发布包](https://github.com/wing0828/defense-ledger/releases/latest) · [安全问题反馈](SECURITY.md)

在 Claude Code、Codex、Grok Build 和 Antigravity 中审查安全证据，开展应急响应演练。随附的 Python 中间件可以为 Flask（WSGI）和 FastAPI（ASGI）设置请求限额，拦截对诱饵路径的访问。

## 安装

使用 Node.js 22.20 或更高版本，在项目根目录运行 [Skills CLI](https://github.com/vercel-labs/skills)。检查源码后，按提示选择要安装到的工具。

```sh
npx skills add wing0828/defense-ledger --skill defense-ledger
```

如果只想查看可用技能，请运行 `npx skills add wing0828/defense-ledger --list`。手动安装时，下载 [v1.4.0 技能包](https://github.com/wing0828/defense-ledger/releases/download/v1.4.0/defense-ledger-v1.4.0.zip) 并核对[校验值](https://github.com/wing0828/defense-ledger/releases/tag/v1.4.0)，再将解压后的整个 `defense-ledger` 文件夹放到下列目录。

| 工具 | 项目中的安装目录 | 调用方式 |
|---|---|---|
| Claude Code | `.claude/skills/` | `/defense-ledger` |
| Codex | `.agents/skills/` | `$defense-ledger` |
| Grok Build 终端 | `.grok/skills/` | `/defense-ledger` |
| Grok Build 的 Agents Window、Antigravity | `.agents/skills/` | `/defense-ledger` |

参阅[其他客户端及网页版的安装说明](README.md#choose-your-ai-host)。如果聊天工具不支持安装技能，可以附上 [SKILL.md](skills/defense-ledger/SKILL.md) 和本次审查所需的参考资料，使用脱敏数据试运行。

```text
请用 Defense Ledger 审查以下虚构案例，并用中文回答。
撤销权限的工单已完成，但最新的实际权限报告中仍保留该角色。
请分别列出互相冲突的证据、待确认的事实和各负责人需要复核的事项。
不要向外部发送数据，也不要改动实际环境。
```

## 本地自检

支持 macOS、Windows 和 Linux，需要 Python 3.10 或更高版本。进入已安装的技能目录运行以下命令。Windows 用户可将 `python3` 换成 `python`。

```sh
python3 -I scripts/selfcheck.py --json
```

![诱饵请求返回 404，正常请求返回 200，超额请求返回 429，修改后的测试副本被恢复。](docs/selfcheck.gif)

自检为同一来源设置了 1 次正常请求的限额。诱饵请求不占用额度。`repairs=1` 表示成功恢复了 1 次临时副本。`ESCALATE` 是关联模拟事件后得到的演练结果。

## 接入应用

**安装技能不会自动拦截流量。** 请先审查 [guard.py](skills/defense-ledger/scripts/guard.py)，将其复制到项目中并命名为 `defense_guard.py`，再按应用类型选择对应的接入方式。

```python
from defense_guard import ASGIGuard, Guard

policy = dict(limit=30, window=10, decoy_paths=["/lab-token"], observe_only=True)
flask_app.wsgi_app = Guard(flask_app.wsgi_app, **policy)
application = ASGIGuard(api, **policy)
```

- 观察模式会将所有请求转发给应用。选择业务未使用的路径，检查反向代理传递的客户端地址、正常流量和误报情况。
- 启用拦截时，使用 `observe_only=False` 创建新实例。在同一主机的多个进程间共享 SQLite 配额时，请为观察和拦截模式分别使用独立的数据库。
- 文件监视器只跟踪新目录中的诱饵文件。自动恢复使用另一份可丢弃的静态文件副本，并校验从可信渠道获得的 SHA-256。可选的 Ed25519 签名验证需要安装 `cryptography`。
- 在操作系统中管理文件读取权限。要接入 Windows 4663 和 macOS NOTIFY_OPEN 事件，需要另行配置已获授权的采集器。

[部署与回滚](skills/defense-ledger/references/protection.md) · [诱饵和签名验证](skills/defense-ledger/references/signals.md) · [应急演练](skills/defense-ledger/references/drill.md) · [77 个候选技能调研](docs/survey.md) · [MIT](LICENSE)
