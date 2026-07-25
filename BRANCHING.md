# 分支管理规范

> 本文档定义本仓库的分支模型、合并流程、命名与提交规范。所有贡献者必须遵守。

---

## 📐 分支模型

| 分支 | 用途 | 是否打包 | 备注 |
|------|------|---------|------|
| `master` | 生产分支 | ✅ 生产包 | 由代码管理人员统一合并，**每周四 12:30** |
| `develop` | 待发布生产分支 | ❌ 不打包 | 等待发布，已通过预生产验证 |
| `staging` | 预生产分支 | ✅ 预生产包 | 预生产数据测试 |
| `testing` | 测试分支 | ✅ 测试包 | 合并后自动打包测试环境 |
| `stable` | 稳定分支 | ❌ 不打包 | 所有开发分支从此检出 |
| `feature` | 开发分支类型 | — | 个人开发分支统称为 feature 分支 |

---

## 🔁 合并流向图

```
┌──────────┐
│  stable  │  ← 稳定分支，起点
└────┬─────┘
     │ 检出
     ▼
┌──────────────┐
│ feature/M-xxx│  ← 个人开发分支
│ feature/F-xxx│
└────┬─────────┘
     │ 开发完成
     ▼
┌──────────┐
│ testing  │  → 自动打包测试环境
└────┬─────┘
     │ 测试通过
     ▼
┌──────────┐
│ staging  │  → 预生产验证
└────┬─────┘
     │ 预生产数据测试无误
     ▼
┌──────────┐
│ develop  │  → 等待发布
└────┬─────┘
     │ 每周四 12:30
     ▼
┌──────────┐
│  master  │  → 生产环境
└──────────┘
```

**⚠️ 唯一反向通道**：仅当紧急换包（hotfix）时，`feature/{name}` → `stable`，其他情况**严禁反向合并**。

---

## 🚦 合并规则（红线）

### ✅ 允许的合并方向

- `feature/{name}` → `testing`
- `feature/{name}` → `staging`
- `feature/{name}` → `develop`
- `feature/{name}` → `stable`（**仅紧急换包**）
- `testing` → `staging`
- `staging` → `develop`
- `develop` → `master`（**仅每周四 12:30 由代码管理人员**）

### ❌ 禁止的反向合并

- `testing` → `feature/{name}`（禁止）
- `staging` → `testing`（禁止）
- `develop` → `staging`（禁止）
- `master` → `develop`（禁止）
- 任何向后合并操作（禁止）

> 一句话：**只能往前推，不能往回合**。

---

## 🏷️ 分支命名规范

### 个人开发分支

| 前缀 | 用途 | 示例 |
|------|------|------|
| `M-` | 飞书需求 | `M-FEISHU-12345-user-auth` |
| `F-` | Bug 修复 | `F-6789-fix-loading-style` |

**格式**：`{前缀}-{任务号}-{功能简述}`（kebab-case，简短清晰）

### 示例

```bash
# 飞书需求
git checkout -b M-FEISHU-12345-add-user-auth

# Bug 修复
git checkout -b F-6789-fix-loading-component-style
```

---

## 📝 Commit 规范

### 格式

```
<type>: <prefix>-<task-id>-<description>

<可选正文>
```

### Type 说明

| Type | 说明 | 适用场景 |
|------|------|---------|
| `feat` | 新功能 | 新增组件、页面、接口等 |
| `fix` | 直接修复 | **一次性提交直接修复问题**，自动修复 DIFF |
| `todo` | 留 TODO | **多次提交暂不修复**，只产生 DIFF，最终修复提交时改用 `fix` |

### 示例

```bash
# ✅ 新功能
feat: M-FEISHU-12345-add-user-login-page

# ✅ 一次性修复
fix: F-6789-fix-loading-component-style

# ✅ 留 TODO（多次提交中间态）
todo: M-FEISHU-12345-refactor-auth-flow

# ❌ 不规范的提交（无法合并）
update code
fix bug
```

### ⚠️ 强制要求

- 提交信息**必须描述改动了哪些组件的功能**
- 不按规范提交的代码**将无法进行合并**

---

## 🔄 代码合并流程详解

### 1. 任务到手：从 Stable 检出开发分支

```bash
# 确保 stable 是最新的
git checkout stable
git pull origin stable

# 检出个人开发分支
git checkout -b M-FEISHU-12345-feature-description
```

### 2. 开发中：多人协作可推送到远程

```bash
# 本地开发完成后
git add .
git commit -m "feat: M-FEISHU-12345-add-new-feature"

# 推送到远程（多人协作时）
git push origin M-FEISHU-12345-feature-description
```

> 💡 **功能上线后，需删除远程中的该开发分支**

### 3. 功能开发完成：合并到 Testing

> **流程**：将远程功能分支拉到本地 → 本地开发分支合并到本地功能分支 → 本地功能分支推送到远端 → Testing 自动打包

```bash
# 拉取最新的 testing 分支
git fetch origin testing
git checkout testing

# 建议重新 pull 获取最新代码
git pull origin testing

# 合并本地开发分支到本地 testing
git merge --no-ff M-FEISHU-12345-feature-description

# 推送到远程，触发自动打包
git push origin testing
```

打包完成后可联系需求进行测试。

### 4. 测试通过：合并到 Staging

```bash
git checkout staging
git pull origin staging
git merge --no-ff testing
git push origin staging
```

### 5. 预生产验证：合并到 Develop

```bash
git checkout develop
git pull origin develop
git merge --no-ff staging
git push origin develop
```

### 6. 发布生产：合并到 Master（仅代码管理人员）

```bash
git checkout master
git pull origin master
git merge --no-ff develop
git push origin master
```

> ⏰ **每周四 12:30** 由代码管理人员执行。

---

## ⚠️ 冲突处理

分支合并期间遇到代码冲突问题：

1. **不要强行合并** —— 立即反馈
2. 联系相关开发人员协商解决
3. 解决冲突后重新提交
4. 重复合并流程

---

## 🚨 紧急换包流程（Hotfix）

仅生产环境出现紧急问题时使用：

```bash
# 1. 从 stable 拉取 hotfix 分支
git checkout stable
git pull origin stable
git checkout -b F-9999-hotfix-urgent-issue

# 2. 修复并提交
git commit -m "fix: F-9999-hotfix-urgent-issue"

# 3. 同步到所有分支
git checkout stable && git merge --no-ff F-9999-hotfix-urgent-issue && git push origin stable
git checkout testing && git merge --no-ff F-9999-hotfix-urgent-issue && git push origin testing
git checkout staging && git merge --no-ff F-9999-hotfix-urgent-issue && git push origin staging
git checkout develop && git merge --no-ff F-9999-hotfix-urgent-issue && git push origin develop
```

---

## 📋 速查表

| 操作 | 命令 |
|------|------|
| 从 stable 拉新分支 | `git checkout stable && git checkout -b M-xxx-desc` |
| 同步远程 | `git fetch origin` |
| 查看所有分支 | `git branch -a` |
| 查看远程分支 | `git branch -r` |
| 删除已合并的本地分支 | `git branch -d M-xxx-desc` |
| 删除远程分支 | `git push origin --delete M-xxx-desc` |
| 查看当前状态 | `git status` |
| 查看提交历史 | `git log --oneline -10` |

---

## 📚 相关文档

- [README.md](./README.md) — 项目说明
- [CLAUDE.md](./CLAUDE.md) — Claude 协作规则
- [AGENTS.md](./AGENTS.md) — 触发规则

---

> **最后更新**：2026-07-25
> **维护者**：代码管理组