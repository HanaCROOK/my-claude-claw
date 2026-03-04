# core/context_builder.py — 超大上下文拼装引擎（核心）
import json
from pathlib import Path
from core.config import GLOBAL_DIR, MEMORY_DIR, CONTEXT_MAX_TOKENS, KNOWLEDGE_EXTENSIONS


class ContextBuilder:
    def __init__(self, project_manager, knowledge_base=None, chat_manager=None):
        self.pm = project_manager
        self.kb = knowledge_base
        self.cm = chat_manager
        self.max_tokens = CONTEXT_MAX_TOKENS

    # --- Layer 1: Global memory ---

    def load_global_memory(self):
        if not MEMORY_DIR.exists():
            return {}
        result = {}
        for f in MEMORY_DIR.iterdir():
            if not f.is_file():
                continue
            try:
                with open(f, "r", encoding="utf-8") as fp:
                    if f.suffix == ".json":
                        result[f.stem] = json.load(fp)
                    else:
                        result[f.stem] = fp.read()
            except Exception:
                pass
        return result

    # --- Layer 2: Project files ---

    def scan_project_files(self):
        knowledge_dir = self.pm.get_project_path() / "knowledge"
        files = []
        if knowledge_dir.exists():
            for f in knowledge_dir.iterdir():
                if f.is_file() and f.suffix in KNOWLEDGE_EXTENSIONS and f.name != "index.json":
                    files.append({"path": str(f), "name": f.name, "type": f.suffix})
        return files

    # --- Layer 3: Module files ---

    def scan_module_files(self):
        module_path = self.pm.get_module_path()
        if not module_path or not module_path.exists():
            return []
        files = []
        for f in module_path.rglob("*"):
            if f.is_file() and f.suffix in KNOWLEDGE_EXTENSIONS:
                files.append({
                    "path": str(f),
                    "name": f.name,
                    "relative": str(f.relative_to(module_path)),
                    "type": f.suffix,
                })
        return files

    # --- Layer 4: Project templates ---

    def load_project_templates(self):
        tpl_dir = self.pm.get_project_path() / "templates"
        templates = {}
        if tpl_dir.exists():
            for f in tpl_dir.rglob("*"):
                if f.is_file():
                    try:
                        with open(f, "r", encoding="utf-8") as fp:
                            templates[f.stem] = fp.read()
                    except Exception:
                        pass
        return templates

    # --- Layer 5: Chat history ---

    def load_chat_context(self, last_n=10):
        if not self.cm or not self.pm.current_chat:
            return []
        chat = self.cm.load_chat(self.pm.current_chat)
        if not chat:
            return []
        return chat.get("turns", [])[-last_n:]

    # --- Assembly ---

    def build_full_context(self, task_description="", last_n_turns=10):
        sections = []

        # 1. Global memory
        memory = self.load_global_memory()
        if memory:
            mem_str = json.dumps(memory, ensure_ascii=False, indent=2)
            sections.append(f"## 全局记忆与规则\n```json\n{mem_str}\n```")

        # 2. Project info
        config = self.pm.get_project_config()
        proj_info = f"## 当前项目: {config.get('name', self.pm.current_project)}"
        if config.get("desc"):
            proj_info += f"\n{config['desc']}"
        sections.append(proj_info)

        # 3. Project knowledge file list
        project_files = self.scan_project_files()
        if project_files:
            flist = "\n".join(f"- {f['name']} ({f['type']})" for f in project_files)
            sections.append(f"## 项目知识库文件\n{flist}")

        # 4. Module context
        if self.pm.current_module:
            mod_info = self.pm.list_modules().get(self.pm.current_module, {})
            sections.append(
                f"## 当前模块: {self.pm.current_module}\n"
                f"类型: {mod_info.get('type', 'local')} | {mod_info.get('desc', '')}"
            )
            module_files = self.scan_module_files()
            if module_files:
                flist = "\n".join(f"- {f['relative']} ({f['type']})" for f in module_files)
                sections.append(f"### 模块文件列表\n{flist}")

        # 5. Knowledge base search
        if task_description and self.kb:
            keywords = task_description.split()[:5]
            results = self.kb.search(keywords)
            if results:
                ref = "\n".join(
                    f"- {r['article']['filename']} (匹配:{r['score']:.1f}, {r['scope']})"
                    for r in results[:10]
                )
                sections.append(f"## 相关参考文章\n{ref}")

        # 6. Project templates
        templates = self.load_project_templates()
        if templates:
            tpl_list = "\n".join(f"- {name}" for name in templates)
            sections.append(f"## 项目模板\n{tpl_list}")

        # 7. Chat history
        chat_turns = self.load_chat_context(last_n_turns)
        if chat_turns:
            history = "\n".join(
                f"**[{t['role']}]** {t['content'][:300]}" for t in chat_turns
            )
            sections.append(f"## 对话历史 (最近{len(chat_turns)}轮)\n{history}")

        # 8. Current task
        if task_description:
            sections.append(f"## 当前任务\n{task_description}")

        full_context = "\n\n---\n\n".join(sections)

        estimated_tokens = len(full_context) // 4
        if estimated_tokens > self.max_tokens:
            char_limit = self.max_tokens * 4
            full_context = full_context[:char_limit] + "\n\n[上下文已截断]"
            estimated_tokens = self.max_tokens

        return {
            "context": full_context,
            "estimated_tokens": estimated_tokens,
            "sections": len(sections),
            "project": self.pm.current_project,
            "module": self.pm.current_module,
            "chat": self.pm.current_chat,
        }

    def export_context_file(self, task_description="", output_path=None):
        result = self.build_full_context(task_description)
        if not output_path:
            output_path = self.pm.get_project_path() / "_context.md"
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(result["context"])
        result["file"] = str(output_path)
        return result
