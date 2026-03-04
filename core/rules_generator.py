# core/rules_generator.py — 自动生成 .cursor/rules，路由器模式（精简版 v2.3）
# 设计原则：注入路由所需最小上下文，其余按需本地读取，不占对话 token
import json
from datetime import datetime
from pathlib import Path
from core.config import (
    CODE_DIR, DATA_ROOT, GLOBAL_DIR, MEMORY_DIR, SKILLS_DIR,
    WORKFLOWS_DIR, WORKSPACE_ROOT, AGENT_TRANSCRIPTS
)
from core.project_manager import ProjectManager
from core.chat_manager import ChatManager
from core.knowledge_base import KnowledgeBase
from core.skill_loader import SkillLoader
from core.sop_runner import SOPRunner

RULES_DIR_LOCAL = CODE_DIR / ".cursor" / "rules"
RULES_DIR_WORKSPACE = WORKSPACE_ROOT / ".cursor" / "rules"


class RulesGenerator:
    def __init__(self, pm: ProjectManager, cm: ChatManager,
                 kb: KnowledgeBase, sl: SkillLoader, sr: SOPRunner):
        self.pm = pm
        self.cm = cm
        self.kb = kb
        self.sl = sl
        self.sr = sr

    def generate(self):
        rules_content = self._build_rules()

        outputs = []
        for rules_dir in [RULES_DIR_LOCAL, RULES_DIR_WORKSPACE]:
            rules_dir.mkdir(parents=True, exist_ok=True)
            rules_file = rules_dir / "ai_context.mdc"
            with open(rules_file, "w", encoding="utf-8") as f:
                f.write(rules_content)
            outputs.append(str(rules_file))

        return outputs[0]

    def _build_rules(self):
        sections = [
            self._section_header(),
            self._section_identity(),
            self._section_learned(),
            self._section_interaction_protocol(),
            self._section_projects_compact(),
            self._section_routing(),
            self._section_skills_compact(),
            self._section_knowledge_compact(),
            self._section_current_project_chats(),
            self._section_paths_compact(),
            self._section_lazy_load_index(),
            self._section_workflow_rules_compact(),
        ]
        return "\n".join(s for s in sections if s)

    # ---- sections ----

    def _section_header(self):
        now = datetime.now().strftime('%Y-%m-%d %H:%M')
        cur_proj = self.pm.current_project or "(未选择)"
        cur_mod = self.pm.current_module or "(未选择)"
        return f"""---
description: AI分身系统 — 路由器模式（精简版 v2.3）
globs:
alwaysApply: true
---
<!-- 自动生成于 {now} | python main.py sync 重新生成 -->
<!-- 当前焦点: {cur_proj} / {cur_mod} -->
"""

    def _section_identity(self):
        memory = self._load_memory()
        owner = memory.get("owner", "User")
        rules = memory.get("rules", [])
        expertise = memory.get("context", {}).get("expertise", [])
        platforms = memory.get("context", {}).get("platforms", [])

        rules_str = "\n".join(f"- {r}" for r in rules)
        exp_str = "、".join(expertise) if expertise else "通用"
        plat_str = "、".join(platforms) if platforms else ""

        return f"""# 身份
你是 {owner} 的AI分身/工作助手。
专长: {exp_str} | 平台: {plat_str}

## 基本规则
{rules_str}
"""

    def _section_learned(self):
        memory = self._load_memory()
        items = memory.get("learned", [])
        if not items:
            return ""
        recent = items[-10:]
        lines = ["# 已学习的偏好"]
        for item in reversed(recent):
            lines.append(f"- [{item.get('date','')}] {item.get('content','')}")
        return "\n".join(lines) + "\n"

    def _section_interaction_protocol(self):
        return """# 对话协议

## 新对话开始
1. **不假设**用户在做什么 → 根据第一句话匹配下方「路由表」
2. 匹配成功 → 「看起来你想做 [XX]，关联到 [项目/模块]，需要我读取文件吗？」
3. 匹配失败 → 列出项目清单让用户选择，或建议创建新项目
4. 确认后 → 自动读取该模块路径下的关键文件（本地读取，不注入上下文）

## 按需加载原则（重要）
- **不要**一次性读取所有文件。先读取路由匹配到的模块，其余按需读取
- 技能/SOP 详情：需要时读取 `00_GLOBAL/skills/<name>.json` 或 `00_GLOBAL/workflows/<name>.json`
- 其他项目详情：需要时读取 `projects/<name>/config.json`
- 历史对话：需要时在 `projects/<name>/chats/` 或 Cursor transcripts 目录中搜索
- 知识库文章：需要时通过 `python main.py kb search <关键词>` 或直接读取文件

## 建议创建新项目
当完全不属于已有项目时：
```
python main.py project create <name> "描述"
python main.py module create <module> "描述"
python main.py s
```

## 偏好实时捕获（重要）
当用户在对话中**表达偏好、批评或习惯**时（例如"以后别这样""我更喜欢X""表格太多了"）：
1. 立即识别这是一条偏好
2. 主动提议：「我注意到你偏好 XXX，要我记下来吗？」
3. 用户确认后立即执行 `python main.py learn "偏好内容"`
4. 不要攒到对话结束才处理——偏好随时记，摘要最后做
5. 判断范围：影响所有项目的 → 全局偏好；只影响当前模块的 → 在 learn 内容前加 `[模块名]`

## 对话结束（记忆闭环）
用户说"搞完了/结束/finish"时：
1. 回顾是否有遗漏的偏好 → 补充 learn
2. 生成摘要 → `python main.py cf <chat_id> "摘要"`

## 技能自进化
无匹配 Skill 时 → 创建 SKILL.md 到 `.cursor/skills/<name>/SKILL.md` → `python main.py s`
"""

    # ---- 精简版：项目全览 ----

    def _section_projects_compact(self):
        lines = ["# 项目全览"]
        current = self.pm.current_project
        all_projects = self.pm.list_projects()

        for proj_name in all_projects:
            config = self._load_project_config(proj_name)
            status = config.get("status", "")
            modules = config.get("modules", {})
            is_current = (proj_name == current)

            if is_current:
                # 当前项目：展开模块详情
                lines.append(f"## ★ {proj_name} [{status}] （当前）")
                if config.get("desc"):
                    lines.append(f"> {config['desc']}")
                if modules:
                    lines.append("| 模块 | 类型 | 说明 | 状态 | 路径 |")
                    lines.append("|---|---|---|---|---|")
                    for mname, minfo in modules.items():
                        mtype = "链接" if minfo.get("type") == "linked" else "本地"
                        mstatus = minfo.get("status", "")
                        mpath = minfo.get("path", "") if minfo.get("type") == "linked" else ""
                        star = "→" if mname == self.pm.current_module else ""
                        lines.append(f"| {star}{mname} | {mtype} | {minfo.get('desc','')} | {mstatus} | `{mpath}` |")
                lines.append("")
            else:
                # 其他项目：一行摘要
                mod_names = ", ".join(modules.keys()) if modules else "无模块"
                lines.append(f"- **{proj_name}** [{status}]: {config.get('desc','')} — 模块: {mod_names}")

        if len(all_projects) > 1:
            lines.append(f"\n_其他项目详情: 读取 `projects/<name>/config.json` 或 `python main.py pi <name>`_")

        # 未纳管文件夹：只报数量
        workspace_dirs = self._scan_workspace_dirs()
        if workspace_dirs:
            lines.append(f"\n工作区有 {len(workspace_dirs)} 个未纳管文件夹 → `python main.py status` 查看")

        return "\n".join(lines) + "\n"

    # ---- 精简版：路由表（保留，核心功能）----

    def _section_routing(self):
        all_routes = []
        for proj_name in self.pm.list_projects():
            config = self._load_project_config(proj_name)
            for mname, minfo in config.get("modules", {}).items():
                keywords = minfo.get("routing_keywords", [])
                if not keywords:
                    keywords = self._auto_keywords(mname, minfo)
                all_routes.append({
                    "project": proj_name,
                    "module": mname,
                    "keywords": keywords,
                    "desc": minfo.get("desc", ""),
                })

        if not all_routes:
            return ""

        lines = ["# 路由表",
                 "| 关键词 | → 项目/模块 | 说明 |",
                 "|---|---|---|"]
        for r in all_routes:
            kw = "、".join(r["keywords"][:5])
            lines.append(f"| {kw} | {r['project']}/{r['module']} | {r['desc']} |")

        return "\n".join(lines) + "\n"

    # ---- 精简版：技能/SOP 只列名称 ----

    def _section_skills_compact(self):
        skills = self.sl.list_skills()
        sops = self.sr.list_sops()

        lines = [f"# 可用能力: {len(skills)}技能 + {len(sops)}SOP"]

        if skills:
            skill_names = ", ".join(f"`{s}`" for s in skills)
            lines.append(f"技能: {skill_names}")
            lines.append(f"_详情: 读取 `{SKILLS_DIR}/<name>.json`_")

        if sops:
            sop_names = ", ".join(f"`{s['name']}`" for s in sops)
            lines.append(f"SOP: {sop_names}")
            lines.append(f"_详情: 读取 `{WORKFLOWS_DIR}/<name>.json`_")

        return "\n".join(lines) + "\n"

    # ---- 精简版：知识库只报统计 ----

    def _section_knowledge_compact(self):
        proj_count = len(self.kb.list_all("project"))
        global_count = len(self.kb.list_all("global"))
        total = proj_count + global_count
        if total == 0:
            return "# 知识库: 空（需要往 knowledge/ 添加文章）\n"
        return f"# 知识库: {proj_count}项目 + {global_count}全局 篇\n_搜索: `python main.py kb search <关键词>` 或直接读取文件_\n"

    # ---- 精简版：只列当前项目的对话 ----

    def _section_current_project_chats(self):
        current = self.pm.current_project
        if not current:
            return ""
        chats_dir = self.pm.projects_dir / current / "chats"
        if not chats_dir.exists():
            return ""

        chats = []
        for f in sorted(chats_dir.glob("*.json"), reverse=True):
            try:
                with open(f, "r", encoding="utf-8") as fh:
                    chat = json.load(fh)
                chats.append({
                    "title": chat.get("title", f.stem),
                    "module": chat.get("module", ""),
                    "summary": chat.get("summary", ""),
                })
            except Exception:
                pass

        if not chats:
            return ""

        lines = [f"# 当前项目对话（{current}）"]
        for c in chats[:8]:
            mod = f"[{c['module']}]" if c.get("module") else ""
            summary = f" — {c['summary'][:60]}" if c.get("summary") else ""
            lines.append(f"- {c['title']} {mod}{summary}")

        other_projects = [p for p in self.pm.list_projects() if p != current]
        if other_projects:
            lines.append(f"_其他项目对话: 读取 `projects/<name>/chats/`_")

        return "\n".join(lines) + "\n"

    # ---- 精简版：路径只列当前项目 + 全局 ----

    def _section_paths_compact(self):
        lines = [
            "# 关键路径",
            f"- 代码(git): `{CODE_DIR}`",
            f"- 数据: `{DATA_ROOT}`",
            f"- 工作区: `{WORKSPACE_ROOT}`",
        ]

        if DATA_ROOT != CODE_DIR:
            lines.append(f"- ⚠ 便携模式: 数据指向 `{DATA_ROOT}`")

        current = self.pm.current_project
        if current:
            config = self._load_project_config(current)
            lines.append(f"\n## 当前项目模块路径（{current}）")
            for mname, minfo in config.get("modules", {}).items():
                if minfo.get("type") == "linked":
                    lines.append(f"- {mname}: `{minfo['path']}`")
                else:
                    lines.append(f"- {mname}: `{self.pm.projects_dir / current / 'modules' / mname}`")

        return "\n".join(lines) + "\n"

    # ---- 按需加载索引（告诉 AI 去哪里找，而不是直接注入）----

    def _section_lazy_load_index(self):
        transcript_count = 0
        if AGENT_TRANSCRIPTS and Path(AGENT_TRANSCRIPTS).exists():
            transcript_count = len(list(Path(AGENT_TRANSCRIPTS).glob("*.jsonl")))

        lines = ["# 按需检索索引（不要预加载，用到时再读取）"]
        lines.append(f"- Cursor 历史对话: `{AGENT_TRANSCRIPTS}` ({transcript_count}个记录)")
        lines.append(f"- 全局记忆: `{MEMORY_DIR / 'global_memory.json'}`")
        lines.append(f"- 技能详情: `{SKILLS_DIR}/<name>.json`")
        lines.append(f"- SOP详情: `{WORKFLOWS_DIR}/<name>.json`")
        lines.append(f"- 项目配置: `{self.pm.projects_dir}/<project>/config.json`")
        lines.append(f"- 项目对话: `{self.pm.projects_dir}/<project>/chats/`")
        lines.append(f"- 项目知识: `{self.pm.projects_dir}/<project>/knowledge/`")

        return "\n".join(lines) + "\n"

    # ---- 精简版：工作流规则 ----

    def _section_workflow_rules_compact(self):
        return """# 工作流规则
- 产出保存到对应模块文件夹，分析结果反写 `knowledge/`
- 模块有独立脚本时先确认是否需要运行
- 状态变化后提醒 `python main.py s`，里程碑时建议同步 GitHub
- 状态值: 进行中 | 基本完成 | 优化中 | 烂尾 | 已归档

## 命令速查
```
python main.py s                    # sync（重新生成此文件）
python main.py st                   # status（全局状态）
python main.py pi [name]            # project info
python main.py cf <id> "摘要"       # chat finish（记忆闭环）
python main.py learn "内容"         # 记录偏好
python main.py sk list|new|show     # 技能管理
python main.py kb search <关键词>   # 知识库搜索
python main.py config dataroot <路径> # 切换数据源
```
"""

    # ---- 辅助方法 ----

    def _load_memory(self):
        mem_file = MEMORY_DIR / "global_memory.json"
        if mem_file.exists():
            try:
                with open(mem_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    def _load_project_config(self, proj_name):
        config_file = self.pm.projects_dir / proj_name / "config.json"
        if config_file.exists():
            try:
                with open(config_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {"name": proj_name, "desc": "", "modules": {}, "status": ""}

    def _scan_workspace_dirs(self):
        managed_paths = set()
        for proj_name in self.pm.list_projects():
            config = self._load_project_config(proj_name)
            for minfo in config.get("modules", {}).values():
                if minfo.get("path"):
                    managed_paths.add(Path(minfo["path"]).resolve())
        managed_paths.add(CODE_DIR.resolve())

        skip_names = {"my-ai-coder", "node_modules", "output", "__pycache__", "docs"}
        results = []
        if WORKSPACE_ROOT.exists():
            for d in sorted(WORKSPACE_ROOT.iterdir()):
                if not d.is_dir() or d.name.startswith(".") or d.resolve() in managed_paths or d.name in skip_names:
                    continue
                results.append(d.name)
        return results[:15]

    def _auto_keywords(self, module_name, module_info):
        keyword_map = {
            "wechat": ["公众号", "微信", "WeChat", "推文"],
            "redbook": ["小红书", "种草", "RedBook", "笔记"],
            "blog": ["博客", "Neolish", "AI营销", "Dify", "note.com"],
            "youtube": ["YouTube", "视频分析", "NotebookLM", "字幕"],
            "seo": ["SEO", "AEO", "流量", "关键词", "搜索优化"],
        }
        if module_name in keyword_map:
            return keyword_map[module_name]
        desc = module_info.get("desc", "")
        return [module_name] + ([desc] if desc else [])
