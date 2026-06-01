# 小红书爆款自动化工作流

> 一句话总结：用户输入主题 → LLM 生成 500–800 字爆款文案 → AI 配图 → 一键发布到小红书。  
> 全程可观测、可干预、可重试。

<div align="center">

![Workflow](https://img.shields.io/badge/Workflow-6_Nodes-ff2442?style=flat-square)
![Tests](https://img.shields.io/badge/Tests-220%2F220_passing-50c878?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776ab?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-blue?style=flat-square)

</div>

---

## 🎬 在线演示

👉 **[GitHub Pages 在线演示](https://chenjianwei-dbdx.github.io/xiaohongshu_workflow/demo/)**  
（点击节点，逐步展开数据流向，支持查看文案生成器、一键发布内部流水线）

> 录屏 / 截图见 `docs/` 目录，README 中以 GIF 占位（首次 release 后替换）。

---

## 🏗️ 架构图

```mermaid
flowchart LR
    A[用户输入主题] -->|HTTP POST| B[/api/workflow/start/]
    B --> C[WorkflowEngine]
    C --> D{{节点 1: generator<br/>MiniMax-M2.7}}
    D --> E{字数 500-800 ?}
    E -->|否| F[回流改写]
    F --> D
    E -->|是| G{{用户确认}}
    G -->|满意| H{{节点 2: image_gen<br/>image-01}}
    H --> I{{节点 3: publisher<br/>social-auto-upload}}
    I --> J[返回笔记 URL]
    G -->|重写| D

    style A fill:#ff2442,color:#fff
    style B fill:#ff7e5f,color:#fff
    style D fill:#ff7e5f,color:#fff
    style G fill:#fbbf24,color:#000
    style H fill:#a855f7,color:#fff
    style I fill:#ec4899,color:#fff
    style J fill:#50c878,color:#fff
```

---

## ✨ 核心特性

| 模块 | 能力 | 状态 |
|------|------|------|
| 🎯 主题解析 | 关键词提取 / 风格路由 | ✅ |
| 📝 文案生成 | MiniMax-M2.7 / 500–800 字 / 多轮改写 | ✅ |
| 🎨 AI 配图 | image-01 / 1–9 张 | ✅ |
| 🚀 一键发布 | social-auto-upload / 草稿 / 多账号 | ✅ |
| 🔄 可观测 | 延迟 / Token / 重试 / 节点状态 | ✅ |
| 🌐 Web UI | Vanta Net 背景 / 玻璃拟态 / 暗色主题 | ✅ |

---

## 🚀 快速开始

### 1. 克隆并安装
```bash
git clone https://github.com/chenjianwei-dbdx/xiaohongshu_workflow.git
cd xiaohongshu_workflow
uv sync
```

### 2. 启动服务
```bash
uv run xiaohongshu-api
# 服务运行在 http://localhost:5555
```

### 3. 触发工作流
```bash
curl -X POST http://localhost:5555/api/workflow/start \
  -H "Content-Type: application/json" \
  -d '{"query": "高效学习技巧", "dry_run": false}'
```

### 4. 打开前端
浏览器访问 `frontend/index.html`（也可由 FastAPI 静态托管在 `/` 路径）

---

## 📡 API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| `POST` | `/api/workflow/start` | 启动工作流（query + dry_run） |
| `GET` | `/api/workflow/status` | 查询当前状态 |
| `POST` | `/api/workflow/login` | 登录态初始化（扫码） |
| `GET` | `/api/login/status` | 登录态查询 |
| `GET` | `/api/workflow/qrcode` | 获取登录二维码 |
| `POST` | `/api/workflow/publish` | 手动发布已生成内容 |
| `GET` | `/health` | 健康检查 |
| `GET` | `/docs` | Swagger UI |

完整端点见 `src/api.py`（共 30+ 路由）。

---

## 🧱 项目结构

```
xiaohongshu_workflow/
├── src/                      # 后端核心
│   ├── api.py               # FastAPI 入口（30+ 路由）
│   ├── workflow.py          # 工作流引擎
│   ├── registry.py          # 节点注册表
│   ├── storage.py           # 持久化
│   ├── models.py            # Pydantic 数据模型
│   ├── config.py            # 配置加载
│   └── nodes/               # 工作流节点（可插拔）
│       ├── base.py          # 节点基类
│       ├── generator.py     # 文案生成节点
│       ├── image_gen.py     # AI 配图节点
│       └── publisher.py     # 一键发布节点
├── frontend/                 # Web UI（Vanta Net + 玻璃拟态）
├── demo/                    # 静态工作流演示（GitHub Pages）
│   ├── index.html
│   ├── styles.css
│   └── app.js
├── tests/                    # 220 个测试用例
│   ├── test_api.py          # API 集成测试
│   ├── test_workflow.py     # 工作流引擎测试
│   ├── test_storage.py      # 存储测试
│   ├── test_e2e.py          # 端到端测试
│   └── test_nodes/          # 节点单元测试
├── data/                     # 运行时数据（图片、Cookie）
├── docs/                     # 文档 / 截图 / 录屏
├── xhs-downloader/           # 浏览器自动化依赖
├── AGENTS.md                 # 触发规则
├── CLAUDE.md                 # Claude 协作规则
├── pyproject.toml
└── README.md
```

---

## 🧪 运行测试

```bash
uv run pytest                 # 全部 220 个测试
uv run pytest -x --tb=short   # 失败时立即停止
uv run pytest tests/test_nodes/test_generator.py   # 单文件
```

**当前状态**：220 / 220 通过 ✅（用时 ~35s）

---

## 🎨 截图 / 录屏

> 待首次 release 后补充。

| 入口 | 截图 | 录屏 |
|------|------|------|
| 主舞台 | `docs/screenshot-main.png` | `docs/demo-main.gif` |
| 文案生成内部 | `docs/screenshot-generator.png` | `docs/demo-generator.gif` |
| 一键发布内部 | `docs/screenshot-publisher.png` | `docs/demo-publisher.gif` |

---

## 🛠️ 技术栈

- **后端**：FastAPI 0.115 + Uvicorn + Pydantic 2
- **LLM**：MiniMax-M2.7（文案生成）
- **图像**：image-01（多尺寸生成）
- **发布**：social-auto-upload（Playwright 自动化）
- **前端**：原生 HTML + Vanta.js（3D 粒子背景）+ 玻璃拟态 CSS
- **测试**：pytest + pytest-asyncio
- **包管理**：uv

---

## 📋 路线图

- [x] 工作流引擎 + 3 个核心节点
- [x] FastAPI 服务 + 30+ 路由
- [x] Web UI（Vanta 背景 + 玻璃拟态）
- [x] 220 个测试全通过
- [x] 静态演示页面（GitHub Pages）
- [ ] 录屏 GIF + 截图替换占位
- [ ] 主题风格学习（style_learner 模块）
- [ ] 多账号管理 UI
- [ ] Docker 一键部署
- [ ] GitHub Actions CI

---

## 📜 许可证

MIT License © 2026 chenjianwei-dbdx

---

## 🔗 相关链接

- 在线演示：https://chenjianwei-dbdx.github.io/xiaohongshu_workflow/demo/
- GitHub：https://github.com/chenjianwei-dbdx/xiaohongshu_workflow
- 问题反馈：https://github.com/chenjianwei-dbdx/xiaohongshu_workflow/issues
