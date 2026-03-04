# 🦞 my-claude-claw

**Local Claude Plugin for Project Management, Memory System & Intelligent Routing**

[English](#english) | [中文](#中文) | [日本語](#日本語)

---

<a name="english"></a>
## 🇬🇧 English

### What is my-claude-claw?

A local plugin system for Claude (Cursor AI) that provides:

- 🏗️ **4-Layer Knowledge Architecture**: Global → Project → Module → Chat
- 🧭 **Intelligent Routing**: Auto-match projects/modules by keywords
- 🔄 **Memory Loop**: Learn preferences + auto-save summaries
- 🧩 **Skill Self-Evolution**: AI auto-creates missing skills
- 💾 **Code/Data Separation**: Support external drives for data
- 🔗 **Cross-Directory Linking**: Link external projects without copying

### Why?

| Cursor Native | my-claude-claw Adds |
|---------------|---------------------|
| "What you just did" (summary) | "What your whole world looks like" (routing map) |
| Current workspace only | Cross-directory, cross-drive linking |
| Session memory only | Persistent memory across conversations |
| Manual rules | Auto-generated from JSON config |

**One sentence: Cursor tells AI "what you just did", my-claude-claw tells AI "what your whole world looks like".**

### Quick Start

```bash
# 1. Clone
git clone https://github.com/HanaCROOK/my-claude-claw.git
cd my-claude-claw

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure workspace
python main.py config workspace "C:/your/cursor/workspace"

# 4. Sync (generate .cursor/rules)
python main.py sync
```

### CLI Commands

```bash
python main.py s                    # sync - generate rules
python main.py st                   # status - show current state
python main.py project list         # list all projects
python main.py module link <name> <path> "description"  # link external project
python main.py learn "preference"   # record user preference
python main.py cf <id> "summary"    # finish chat with summary
python main.py sk new <name> "desc" # create new skill
```

### Architecture

```
my-claude-claw/
├── core/                    # Core engine (10 modules)
├── 00_GLOBAL/               # Global layer
│   ├── memory/              # Identity + preferences
│   ├── skills/              # Reusable skill definitions
│   ├── workflows/           # SOP workflow definitions
│   └── templates/           # Prompt/style templates
├── projects/                # Project layer (can point to external drive)
│   └── project_example/
│       ├── config.json      # Module config + routing keywords
│       ├── knowledge/       # Project knowledge base
│       └── chats/           # Chat records + summaries
├── main.py                  # CLI entry point
└── settings.json            # Portable configuration
```

---

<a name="中文"></a>
## 🇨🇳 中文

### 什么是 my-claude-claw？

一个本地 Claude 插件系统（适用于 Cursor AI），提供：

- 🏗️ **四层知识体系**：全局→项目→模块→对话
- 🧭 **智能路由**：根据关键词自动匹配项目/模块
- 🔄 **记忆闭环**：学习偏好 + 自动保存摘要
- 🧩 **技能自进化**：AI 自动创建缺失技能
- 💾 **代码/数据分离**：支持移动硬盘存储数据
- 🔗 **跨目录链接**：链接外部项目而不复制文件

### 为什么需要它？

| Cursor 原生 | my-claude-claw 补充 |
|-------------|---------------------|
| "你刚才在做什么"（摘要） | "你整个世界长什么样"（路由表） |
| 只知当前工作区 | 跨目录、跨硬盘链接 |
| 只在当轮有效 | 跨对话持久记忆 |
| 手动写规则 | 从 JSON 配置自动生成 |

**一句话：Cursor 告诉 AI "你刚才在做什么"，my-claude-claw 告诉 AI "你整个世界长什么样"。**

### 快速开始

```bash
# 1. 克隆
git clone https://github.com/HanaCROOK/my-claude-claw.git
cd my-claude-claw

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置工作区
python main.py config workspace "C:/your/cursor/workspace"

# 4. 同步（生成 .cursor/rules）
python main.py sync
```

### 常用命令

```bash
python main.py s                    # 同步 - 生成规则
python main.py st                   # 状态 - 查看当前状态
python main.py project list         # 列出所有项目
python main.py module link <名称> <路径> "描述"  # 链接外部项目
python main.py learn "偏好内容"      # 记录用户偏好
python main.py cf <id> "摘要"        # 完结对话并保存摘要
python main.py sk new <名称> "描述"  # 创建新技能
```

---

<a name="日本語"></a>
## 🇯🇵 日本語

### my-claude-claw とは？

Claude（Cursor AI）用のローカルプラグインシステム：

- 🏗️ **4層ナレッジアーキテクチャ**：グローバル→プロジェクト→モジュール→チャット
- 🧭 **インテリジェントルーティング**：キーワードで自動マッチング
- 🔄 **メモリループ**：好み学習 + 自動サマリー保存
- 🧩 **スキル自己進化**：AI が不足スキルを自動作成
- 💾 **コード/データ分離**：外付けドライブ対応
- 🔗 **クロスディレクトリリンク**：外部プロジェクトをコピーせずリンク

### なぜ必要？

| Cursor ネイティブ | my-claude-claw 補完 |
|-------------------|---------------------|
| 「さっき何をした」（要約） | 「世界全体がどうなっているか」（ルーティングマップ） |
| 現在のワークスペースのみ | クロスディレクトリ、クロスドライブ |
| セッションメモリのみ | 会話をまたぐ永続メモリ |
| 手動ルール | JSON 設定から自動生成 |

**一言で：Cursor は AI に「さっき何をした」を伝え、my-claude-claw は AI に「世界全体がどうなっているか」を伝える。**

### クイックスタート

```bash
# 1. クローン
git clone https://github.com/HanaCROOK/my-claude-claw.git
cd my-claude-claw

# 2. 依存関係インストール
pip install -r requirements.txt

# 3. ワークスペース設定
python main.py config workspace "C:/your/cursor/workspace"

# 4. 同期（.cursor/rules 生成）
python main.py sync
```

---

## 📄 License

MIT License

## 🤝 Contributing

PRs welcome! Please read the architecture docs first.

## 🙏 Credits

Inspired by [OpenClaw](https://github.com/plastic-labs/openclaw-honcho), [Claude-Mem](https://github.com/thedotmack/claude-mem), and Cursor's native Agent Skills.

---

*Built with ❤️ for the Cursor + Claude community*
