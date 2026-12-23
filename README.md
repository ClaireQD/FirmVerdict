# FirmVerdict

CVE 驱动的固件 N-day 自动验证多 Agent 系统：给定一条 CVE 通告和固件镜像，自动完成
固件获取 → rehosting 环境搭建（L0–L4 升线）→ 语义提取与漏洞定位 → 定向探索 →
PoC 生成与验证 → 三值判定报告（受影响 / 不受影响 / 无法判定）。

## 快速开始（Linux 服务器）

```bash
# 0. 环境要求：Ubuntu 22.04，Docker，能访问 LLM API（必要时先配 HTTPS_PROXY）
# 1. 安装依赖与 FirmAE（见 docs/checklist-MS0.md）
./bootstrap.sh
# 2. 激活环境
source .venv/bin/activate
# 3. 启动 Claude Code（orchestrator）
claude
```

## 架构一览

| 模块 | 内容 | 负责 Agent |
|---|---|---|
| CM1 | 固件获取与提取 | firmware-acquirer |
| CM2 | 服务级 rehosting（L0–L4 升线 + LLM 修复循环） | rehost-engineer |
| CM3 | advisory 语义提取 + 漏洞函数定位 | advisory-analyst + binary-locator |
| CM4 | 定向探索（规范驱动直写优先，AFL++ 二线） | directed-fuzzer |
| CM5 | PoC 最小化与验证 + 三值判定报告 | poc-forge + judge-reporter |

七个 subagent 由 orchestrator（Claude Code）调度，只通过 schema 校验的工件文件通信，
全部状态迁移走 `tools/case.py` 状态机总线（PreToolUse hook 强制校验）。

## 目录一览

- `CLAUDE.md` — orchestrator 契约（三条铁律 + case 状态机）
- `.claude/agents/` — 7 个 subagent 定义
- `.claude/skills/` — 操作手册：FirmAE 运维 / 状态机 / Ghidra 批量分析 / NVD 查询 / FortiGate rehost / 修复原语库（40 条，含出处标注）
- `tools/` — 自研 CLI（`case.py` 是唯一状态写入通道，其余为 CPE 匹配、Ghidra headless、NVD 客户端、PoC 最小化、服务探测等）
- `schema/` — case / targets / verdict 三个 JSON Schema
- `advisory/` — advisory 规范提取的 spec 格式
- `docker/`、`docker-compose.yml` — 运行容器环境
- `docs/` — 里程碑验收清单（MS0–MS5）、架构决策记录、选例标准

## 状态机操作

```bash
python tools/case.py init cases/CVE-2020-9054__zyxel_nas210 --cve CVE-2020-9054 --device "Zyxel NAS210"
python tools/case.py status cases/CVE-2020-9054__zyxel_nas210
python tools/case.py set-state cases/CVE-2020-9054__zyxel_nas210 acquiring --reason "开始下载固件"
python tools/case.py log cases/CVE-2020-9054__zyxel_nas210 "FirmAE 实例创建成功"
python tools/case.py list
```

## Case 状态机

```
new → acquiring → extracted → rehosting → analyzing → exploring → verifying → verdicted
      └──────fail──────┴──────────┴───────────┴───────────┴───────────┴──────→ failed
```

- 只有 `tools/case.py set-state` 能迁移状态（PreToolUse hook 校验）。
- failed 非终态：retry / 换策略 / manual 三分支由 orchestrator 仲裁。
- rehosting 收敛条件是 L4（目标服务可交互），不是 boot。

## 说明

- 本仓库当前只包含系统代码与操作手册；案例数据集（`cases/`，35 个 CVE-固件对及其证据包）与固件镜像另行发布。
- 所有固件分析与漏洞复现均应在隔离的实验室 rehosting 环境中进行，不得访问任何第三方基础设施。
