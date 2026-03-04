# main.py — AI分身 CLI 入口
import sys
import json
from core.project_manager import ProjectManager
from core.chat_manager import ChatManager
from core.context_builder import ContextBuilder
from core.knowledge_base import KnowledgeBase
from core.skill_loader import SkillLoader
from core.sop_runner import SOPRunner
from core.template_loader import TemplateLoader
from core.batch_processor import BatchProcessor
from core.rules_generator import RulesGenerator


def show_help():
    print("""
私人AI分身 · 本地项目管理外壳 v2.2

用法: python main.py <命令> [参数]    别名在括号中

状态/同步:
  status  (st)                          当前状态
  sync    (s)                           同步 .cursor/rules
  config  dataroot <path>               设置数据目录（本地 or 移动硬盘）

项目:
  project list                          列出所有项目
  project switch <name>                 切换项目
  project create <name> [desc]          创建新项目
  project setstatus <status>            设置项目状态
  project info [name]  (pi [name])      显示项目详情

模块:
  module list                           列出当前项目模块
  module switch <name>                  切换模块
  module create <name> [desc]           创建本地模块
  module link <name> <path> [desc]      链接外部项目
  module setstatus <name> <status>      设置模块状态

对话:
  chat list                             列出对话
  chat new [title]                      创建新对话
  chat switch <id>                      切换对话
  chat rename <id> <new title>          重命名对话
  chat finish <id> "摘要"  (cf <id>)    完结对话+生成摘要+自动sync

记忆:
  learn "内容"                          记录用户偏好/经验

知识库:
  kb list [--global]                    列出知识库文章
  kb add <file> [--lang xx]             添加文章
  kb search <keywords...>               搜索知识库

技能/SOP:
  sk list                               列出技能
  sk new <name> "描述"                  创建新技能
  sk show <name>                        查看技能详情
  sop list                              列出SOP
  sop run <name> [input]                执行SOP
  template list                         列出模板
""")


def init():
    pm = ProjectManager()
    cm = ChatManager(pm)
    kb = KnowledgeBase(pm)
    sl = SkillLoader(pm)
    sr = SOPRunner(pm, sl)
    tl = TemplateLoader()
    bp = BatchProcessor(pm, sr)
    cb = ContextBuilder(pm, kb, cm)
    rg = RulesGenerator(pm, cm, kb, sl, sr)
    return pm, cm, kb, sl, sr, tl, bp, cb, rg


def auto_sync(rg):
    path = rg.generate()
    print(f"🔄 .cursor/rules 已更新: {path}")


def cmd_status(pm, cm, kb, sl, sr):
    config = pm.get_project_config()
    print(f"📁 项目: {pm.current_project} [{config.get('status', '')}]")
    print(f"📦 模块: {pm.current_module or '(未选择)'}")
    print(f"💬 对话: {pm.current_chat or '(未选择)'}")
    print(f"📚 知识库: {len(kb.list_all())} 篇 (项目) / {len(kb.list_all('global'))} 篇 (全局)")
    print(f"🔧 技能: {len(sl.list_skills())} 个 | 📋 SOP: {len(sr.list_sops())} 个")
    modules = pm.list_modules()
    if modules:
        print(f"📂 模块 ({len(modules)}):")
        for name, info in modules.items():
            icon = "🔗" if info.get("type") == "linked" else "📂"
            status = f"[{info.get('status', '')}]" if info.get("status") else ""
            script = f"⚡{info['script_cmd']}" if info.get("has_script") else ""
            print(f"   {icon} {name}: {info.get('desc', '')} {status} {script}")


def cmd_project(args, pm, rg):
    if not args:
        print("用法: project list | info [name] | switch <name> | create <name> [desc] | setstatus <status>")
        return
    sub = args[0]
    if sub == "list":
        for p in pm.list_projects():
            marker = " → " if p == pm.current_project else "   "
            config_f = pm.projects_dir / p / "config.json"
            desc = ""
            if config_f.exists():
                with open(config_f, "r", encoding="utf-8") as f:
                    c = json.load(f)
                desc = f" [{c.get('status', '')}] {c.get('desc', '')}"
            print(f"{marker}{p}{desc}")
    elif sub == "info":
        cmd_project_info(args[1:], pm)
    elif sub == "switch" and len(args) > 1:
        if pm.switch_project(args[1]):
            print(f"✅ 已切换到: {args[1]}")
            auto_sync(rg)
        else:
            print(f"❌ 不存在: {args[1]}")
    elif sub == "create" and len(args) > 1:
        desc = " ".join(args[2:]) if len(args) > 2 else ""
        pm.create_project(args[1], desc)
        print(f"✅ 已创建: {args[1]}")
    elif sub == "setstatus" and len(args) > 1:
        status = " ".join(args[1:])
        config = pm.get_project_config()
        config["status"] = status
        pm.save_project_config(config)
        print(f"✅ 项目状态: {status}")
        auto_sync(rg)


def cmd_module(args, pm, rg):
    if not args:
        print("用法: module list | switch <name> | create <name> [desc] | link <name> <path> [desc] | setstatus <name> <status>")
        return
    sub = args[0]
    if sub == "list":
        modules = pm.list_modules()
        if not modules:
            print("  (无模块)")
        for name, info in modules.items():
            marker = " → " if name == pm.current_module else "   "
            icon = "🔗" if info.get("type") == "linked" else "📂"
            status = f"[{info.get('status', '')}]" if info.get("status") else ""
            path_info = f" → {info['path']}" if info.get("path") else ""
            print(f"{marker}{icon} {name}: {info.get('desc', '')} {status}{path_info}")
    elif sub == "switch" and len(args) > 1:
        if pm.switch_module(args[1]):
            print(f"✅ 模块: {args[1]}")
            auto_sync(rg)
        else:
            print(f"❌ 不存在: {args[1]}")
    elif sub == "create" and len(args) > 1:
        desc = " ".join(args[2:]) if len(args) > 2 else ""
        pm.add_local_module(args[1], desc)
        print(f"✅ 本地模块: {args[1]}")
        auto_sync(rg)
    elif sub == "link" and len(args) > 2:
        desc = " ".join(args[3:]) if len(args) > 3 else ""
        pm.add_linked_module(args[1], args[2], desc)
        print(f"✅ 已链接: {args[1]} → {args[2]}")
        auto_sync(rg)
    elif sub == "link":
        print("用法: module link <名称> <路径> [描述]")
        print("示例: module link seo \"C:\\path\\to\\seo\" \"SEO分析系统\"")
    elif sub == "setstatus" and len(args) > 2:
        status = " ".join(args[2:])
        config = pm.get_project_config()
        if args[1] in config.get("modules", {}):
            config["modules"][args[1]]["status"] = status
            pm.save_project_config(config)
            print(f"✅ 模块 {args[1]} 状态: {status}")
            auto_sync(rg)
        else:
            print(f"❌ 模块不存在: {args[1]}")


def cmd_chat(args, pm, cm, rg=None):
    if not args:
        print("用法: chat list | new [title] | switch <id> | rename <id> <title> | finish <id> \"摘要\" | summary <id> <text>")
        return
    sub = args[0]
    if sub == "list":
        chats = cm.list_chats()
        if not chats:
            print("  (无对话)")
        for c in chats:
            marker = " → " if c["id"] == pm.current_chat else "   "
            mod = f"[{c['module']}]" if c.get("module") else ""
            print(f"{marker}{c['id']} {mod} {c.get('title', '')} ({c['turns']}轮)")
    elif sub == "new":
        title = " ".join(args[1:]) if len(args) > 1 else ""
        cid = cm.create_chat(title=title, module=pm.current_module)
        print(f"✅ 新对话: {cid}")
    elif sub == "switch" and len(args) > 1:
        if cm.switch_chat(args[1]):
            print(f"✅ 对话: {args[1]}")
        else:
            print(f"❌ 不存在: {args[1]}，执行 chat list 查看")
    elif sub == "rename" and len(args) > 2:
        new_title = " ".join(args[2:])
        if cm.rename_chat(args[1], new_title):
            print(f"✅ 已重命名: {args[1]} → {new_title}")
        else:
            print(f"❌ 对话不存在: {args[1]}")
    elif sub == "finish" and len(args) > 2:
        chat_id = args[1]
        summary = " ".join(args[2:])
        result = cm.finish_chat(chat_id, summary)
        if result:
            print(f"✅ 对话已完结: {chat_id}")
            print(f"   摘要文件: {result['summary_file']}")
            if rg:
                auto_sync(rg)
        else:
            print(f"❌ 对话不存在: {chat_id}")
    elif sub == "finish":
        print("用法: chat finish <chat_id> \"摘要文本\"")
    elif sub == "summary" and len(args) > 2:
        text = " ".join(args[2:])
        if cm.update_summary(args[1], text):
            print(f"✅ 摘要已更新: {args[1]}")
        else:
            print(f"❌ 对话不存在: {args[1]}")


def cmd_context(args, pm, cb):
    export = args and args[0] == "export"
    task_words = args[1:] if export else args
    task = " ".join(task_words)

    if export:
        result = cb.export_context_file(task)
        print(f"✅ 已导出: {result['file']}")
        print(f"📊 Token: ~{result['estimated_tokens']:,} | 段落: {result['sections']}")
    else:
        result = cb.build_full_context(task)
        print(result["context"])
        print(f"\n---\n📊 Token: ~{result['estimated_tokens']:,} | 段落: {result['sections']}")


def cmd_kb(args, pm, kb):
    if not args:
        return show_help()
    sub = args[0]
    scope = "global" if "--global" in args else "project"

    if sub == "list":
        articles = kb.list_all(scope)
        if not articles:
            print(f"  ({scope}知识库为空)")
        for a in articles:
            tags = ", ".join(a.get("style_tags", []))
            print(f"  📄 {a['filename']} [{a['lang']}] {tags}")
    elif sub == "add" and len(args) > 1:
        lang = "zh"
        file_path = args[1]
        for i, a in enumerate(args):
            if a == "--lang" and i + 1 < len(args):
                lang = args[i + 1]
        result = kb.add_article(file_path, lang=lang, scope=scope)
        if "error" in result:
            print(f"❌ {result['error']}")
        else:
            print(f"✅ 已添加: {result.get('entry', {}).get('filename', file_path)}")
    elif sub == "search" and len(args) > 1:
        keywords = [a for a in args[1:] if not a.startswith("--")]
        results = kb.search(keywords)
        if not results:
            print("  (无匹配)")
        for r in results:
            print(f"  📄 {r['article']['filename']} (匹配:{r['score']:.1f}) [{r['scope']}]")


def cmd_sop(args, pm, sr):
    if not args:
        return show_help()
    sub = args[0]
    if sub == "list":
        for s in sr.list_sops():
            print(f"  📋 {s['name']} [{s['scope']}]")
    elif sub == "run" and len(args) > 1:
        input_text = " ".join(args[2:]) if len(args) > 2 else ""
        result = sr.generate_sop_prompts(args[1], {"input": input_text})
        if "error" in result:
            print(f"❌ {result['error']}")
        else:
            print(f"📋 SOP: {result['sop']}")
            print(f"📝 {result.get('desc', '')}\n")
            for step in result["steps"]:
                print(f"--- Step {step['step']}: {step['skill']} ---")
                print(f"描述: {step['desc']}")
                print(f"提示词:\n{step['prompt'][:500]}\n")


def cmd_skill(args, sl):
    skills = sl.list_skills()
    if not skills:
        print("  (无技能定义，请在 00_GLOBAL/skills/ 中添加 JSON 文件)")
    for s in skills:
        info = sl.get_skill(s)
        desc = info.get("description", "") if info else ""
        print(f"  🔧 {s}: {desc}")


def cmd_sk(args, sl, rg):
    if not args:
        print("用法: sk list | new <name> \"描述\" | show <name>")
        return
    sub = args[0]
    if sub == "list":
        skills = sl.list_skills()
        if not skills:
            print("  (无技能，请在 00_GLOBAL/skills/ 中添加 JSON)")
        for s in skills:
            info = sl.get_skill(s)
            desc = info.get("description", "") if info else ""
            print(f"  🔧 {s}: {desc}")
    elif sub == "new" and len(args) > 2:
        name = args[1]
        desc = " ".join(args[2:])
        path = sl.create_skill(name, desc)
        print(f"✅ 新技能已创建: {path}")
        print(f"   请编辑 prompt 字段后执行 python main.py s 加载")
        auto_sync(rg)
    elif sub == "new":
        print("用法: sk new <name> \"技能描述\"")
    elif sub == "show" and len(args) > 1:
        info = sl.get_skill(args[1])
        if info:
            print(json.dumps(info, ensure_ascii=False, indent=2))
        else:
            print(f"❌ 技能不存在: {args[1]}，执行 sk list 查看")
    else:
        print("用法: sk list | new <name> \"描述\" | show <name>")


def cmd_template(args, tl):
    print("  📝 文风模板:")
    for s in tl.list_styles():
        print(f"     {s}")
    print("  📝 提示词模板:")
    for p in tl.list_prompts():
        print(f"     {p}")


def cmd_learn(args, pm, rg):
    if not args:
        print("用法: learn \"学到的内容\"")
        return
    content = " ".join(args)
    from core.config import MEMORY_DIR
    from datetime import datetime
    mem_file = MEMORY_DIR / "global_memory.json"
    memory = {}
    if mem_file.exists():
        with open(mem_file, "r", encoding="utf-8") as f:
            memory = json.load(f)
    if "learned" not in memory:
        memory["learned"] = []
    memory["learned"].append({
        "date": datetime.now().strftime("%Y-%m-%d"),
        "source": pm.current_chat or "manual",
        "content": content,
    })
    with open(mem_file, "w", encoding="utf-8") as f:
        json.dump(memory, f, ensure_ascii=False, indent=2)
    print(f"✅ 已记录: {content}")
    auto_sync(rg)


def cmd_config(args):
    from core.config import CODE_DIR
    settings_file = CODE_DIR / "settings.json"

    def load_settings():
        if settings_file.exists():
            with open(settings_file, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}

    def save_settings(s):
        with open(settings_file, "w", encoding="utf-8") as f:
            json.dump(s, f, ensure_ascii=False, indent=2)

    if not args:
        s = load_settings()
        print(f"  data_root:    {s.get('data_root', './')}")
        print(f"  workspace:    {s.get('workspace_root', '')}")
        print(f"  transcripts:  {s.get('agent_transcripts', '')}")
        return

    key = args[0]
    if key == "dataroot":
        if len(args) < 2:
            s = load_settings()
            print(f"  data_root = {s.get('data_root', './')}")
            print("  设置: python main.py config dataroot D:\\AI_DATA")
            return
        new_path = args[1]
        s = load_settings()
        s["data_root"] = new_path
        save_settings(s)
        print(f"✅ data_root → {new_path}")
        print("⚠️  重启后生效。请运行 python main.py sync 更新规则。")
    elif key == "workspace":
        if len(args) < 2:
            s = load_settings()
            print(f"  workspace_root = {s.get('workspace_root', '')}")
            return
        s = load_settings()
        s["workspace_root"] = args[1]
        save_settings(s)
        print(f"✅ workspace_root → {args[1]}")


def cmd_project_info(args, pm):
    proj_name = args[0] if args else pm.current_project
    config_file = pm.projects_dir / proj_name / "config.json"
    if not config_file.exists():
        print(f"❌ 项目不存在: {proj_name}")
        return
    with open(config_file, "r", encoding="utf-8") as f:
        config = json.load(f)
    print(f"📁 项目: {config.get('name', proj_name)}")
    print(f"   说明: {config.get('desc', '')}")
    print(f"   状态: {config.get('status', '未知')}")
    if config.get("github"):
        print(f"   GitHub: {config['github']}")
    modules = config.get("modules", {})
    print(f"   模块 ({len(modules)}):")
    for mname, minfo in modules.items():
        icon = "🔗" if minfo.get("type") == "linked" else "📂"
        status = f"[{minfo.get('status', '')}]" if minfo.get("status") else ""
        script = f" ⚡{minfo['script_cmd']}" if minfo.get("has_script") else ""
        path_info = f"\n      路径: {minfo['path']}" if minfo.get("path") else ""
        keywords = f"\n      关键词: {', '.join(minfo.get('routing_keywords', []))}" if minfo.get("routing_keywords") else ""
        print(f"   {icon} {mname}: {minfo.get('desc', '')} {status}{script}{path_info}{keywords}")


ALIASES = {
    "s": "sync",
    "st": "status",
    "pi": "project_info",
    "cf": "chat_finish",
    "sk": "sk",
}


def main():
    if len(sys.argv) < 2:
        show_help()
        return

    pm, cm, kb, sl, sr, tl, bp, cb, rg = init()
    raw_cmd = sys.argv[1]
    args = sys.argv[2:]

    resolved = ALIASES.get(raw_cmd, raw_cmd)

    if resolved == "config":
        cmd_config(args)
        return

    if resolved == "chat_finish":
        cmd_chat(["finish"] + args, pm, cm, rg)
        return

    if resolved == "project_info":
        cmd_project_info(args, pm)
        return

    dispatch = {
        "status": lambda: cmd_status(pm, cm, kb, sl, sr),
        "sync": lambda: auto_sync(rg),
        "project": lambda: cmd_project(args, pm, rg),
        "module": lambda: cmd_module(args, pm, rg),
        "chat": lambda: cmd_chat(args, pm, cm, rg),
        "context": lambda: cmd_context(args, pm, cb),
        "kb": lambda: cmd_kb(args, pm, kb),
        "sop": lambda: cmd_sop(args, pm, sr),
        "skill": lambda: cmd_skill(args, sl),
        "sk": lambda: cmd_sk(args, sl, rg),
        "template": lambda: cmd_template(args, tl),
        "learn": lambda: cmd_learn(args, pm, rg),
        "help": show_help,
    }

    handler = dispatch.get(resolved)
    if handler:
        handler()
    else:
        print(f"未知命令: {raw_cmd}")
        show_help()


if __name__ == "__main__":
    main()
