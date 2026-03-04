# core/chat_manager.py
import json
from datetime import datetime
from core.project_manager import ProjectManager


class ChatManager:
    def __init__(self, project_manager: ProjectManager):
        self.pm = project_manager

    @property
    def chats_dir(self):
        return self.pm.get_project_path() / "chats"

    def create_chat(self, title="", module=None):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        chat_id = f"chat_{ts}"
        chat_data = {
            "id": chat_id,
            "title": title or chat_id,
            "module": module or self.pm.current_module,
            "created_at": datetime.now().isoformat(),
            "turns": [],
        }
        path = self.chats_dir / f"{chat_id}.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(chat_data, f, ensure_ascii=False, indent=2)
        self.pm.current_chat = chat_id
        self.pm._save_state()
        return chat_id

    def list_chats(self):
        chats = []
        for f in self.chats_dir.glob("*.json"):
            with open(f, "r", encoding="utf-8") as fp:
                data = json.load(fp)
            chats.append({
                "id": data["id"],
                "title": data.get("title", ""),
                "module": data.get("module"),
                "created_at": data.get("created_at"),
                "turns": len(data.get("turns", [])),
            })
        return sorted(chats, key=lambda x: x.get("created_at", ""), reverse=True)

    def load_chat(self, chat_id):
        path = self.chats_dir / f"{chat_id}.json"
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        return None

    def add_turn(self, chat_id, role, content):
        chat = self.load_chat(chat_id)
        if not chat:
            return None
        chat["turns"].append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
        })
        path = self.chats_dir / f"{chat_id}.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(chat, f, ensure_ascii=False, indent=2)
        return chat

    def update_summary(self, chat_id, summary):
        chat = self.load_chat(chat_id)
        if not chat:
            return False
        chat["summary"] = summary
        path = self.chats_dir / f"{chat_id}.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(chat, f, ensure_ascii=False, indent=2)
        return True

    def rename_chat(self, chat_id, new_title):
        chat = self.load_chat(chat_id)
        if not chat:
            return False
        chat["title"] = new_title
        path = self.chats_dir / f"{chat_id}.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(chat, f, ensure_ascii=False, indent=2)
        return True

    def finish_chat(self, chat_id, summary, learnings=None):
        chat = self.load_chat(chat_id)
        if not chat:
            return None

        chat["summary"] = summary
        chat["finished_at"] = datetime.now().isoformat()

        path = self.chats_dir / f"{chat_id}.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(chat, f, ensure_ascii=False, indent=2)

        md_path = self.chats_dir / f"{chat_id}_summary.md"
        module = chat.get("module", "")
        md_lines = [
            f"# {chat.get('title', chat_id)}",
            f"- 模块: {module}" if module else "",
            f"- 完成时间: {chat['finished_at']}",
            f"- 对话轮数: {len(chat.get('turns', []))}",
            "",
            "## 摘要",
            summary,
        ]
        with open(md_path, "w", encoding="utf-8") as f:
            f.write("\n".join(line for line in md_lines if line is not None))

        if learnings:
            self._append_learnings(learnings, chat_id)

        return {"chat_id": chat_id, "summary_file": str(md_path)}

    def _append_learnings(self, learnings, source_chat_id):
        from core.config import MEMORY_DIR
        mem_file = MEMORY_DIR / "global_memory.json"
        memory = {}
        if mem_file.exists():
            with open(mem_file, "r", encoding="utf-8") as f:
                memory = json.load(f)

        if "learned" not in memory:
            memory["learned"] = []

        for item in learnings:
            memory["learned"].append({
                "date": datetime.now().strftime("%Y-%m-%d"),
                "source": source_chat_id,
                "content": item,
            })

        with open(mem_file, "w", encoding="utf-8") as f:
            json.dump(memory, f, ensure_ascii=False, indent=2)

    def switch_chat(self, chat_id):
        if (self.chats_dir / f"{chat_id}.json").exists():
            self.pm.current_chat = chat_id
            self.pm._save_state()
            return True
        return False

    def branch_chat(self, chat_id, from_turn):
        """P2: 从指定轮次分叉新对话"""
        original = self.load_chat(chat_id)
        if not original or from_turn > len(original.get("turns", [])):
            return None
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        new_id = f"chat_{ts}_branch"
        new_chat = {
            "id": new_id,
            "title": f"Branch from {original['title']} @turn {from_turn}",
            "module": original.get("module"),
            "parent": chat_id,
            "branch_from_turn": from_turn,
            "created_at": datetime.now().isoformat(),
            "turns": original["turns"][:from_turn],
        }
        path = self.chats_dir / f"{new_id}.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(new_chat, f, ensure_ascii=False, indent=2)
        self.pm.current_chat = new_id
        self.pm._save_state()
        return new_id
