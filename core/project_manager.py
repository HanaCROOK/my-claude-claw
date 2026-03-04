# core/project_manager.py
import json
from pathlib import Path
from core.config import BASE_DIR, DATA_ROOT, PROJECTS_DIR, DEFAULT_PROJECT

STATE_FILE = DATA_ROOT / ".state.json"


class ProjectManager:
    def __init__(self):
        self.projects_dir = PROJECTS_DIR
        self.current_project = DEFAULT_PROJECT
        self.current_module = None
        self.current_chat = None
        self._load_state()
        self._ensure_project_dirs()

    def _load_state(self):
        if STATE_FILE.exists():
            try:
                with open(STATE_FILE, "r", encoding="utf-8") as f:
                    state = json.load(f)
                self.current_project = state.get("project", DEFAULT_PROJECT)
                self.current_module = state.get("module")
                self.current_chat = state.get("chat")
            except Exception:
                pass

    def _save_state(self):
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump({
                "project": self.current_project,
                "module": self.current_module,
                "chat": self.current_chat,
            }, f, ensure_ascii=False, indent=2)

    def _ensure_project_dirs(self):
        subdirs = ["knowledge", "modules", "chats", "templates", "workflows"]
        for d in subdirs:
            (self.get_project_path() / d).mkdir(parents=True, exist_ok=True)

    def get_project_path(self):
        return self.projects_dir / self.current_project

    # --- Project config ---

    def get_project_config(self):
        config_file = self.get_project_path() / "config.json"
        if config_file.exists():
            with open(config_file, "r", encoding="utf-8") as f:
                return json.load(f)
        return {"name": self.current_project, "desc": "", "modules": {}}

    def save_project_config(self, config):
        config_file = self.get_project_path() / "config.json"
        with open(config_file, "w", encoding="utf-8") as f:
            json.dump(config, f, ensure_ascii=False, indent=2)

    # --- Project CRUD ---

    def list_projects(self):
        if not self.projects_dir.exists():
            return []
        return [p.name for p in self.projects_dir.iterdir() if p.is_dir()]

    def create_project(self, project_name, desc=""):
        project_path = self.projects_dir / project_name
        project_path.mkdir(parents=True, exist_ok=True)
        for sub in ["knowledge", "modules", "chats", "templates", "workflows"]:
            (project_path / sub).mkdir(exist_ok=True)
        config = {"name": project_name, "desc": desc, "modules": {}}
        config_file = project_path / "config.json"
        with open(config_file, "w", encoding="utf-8") as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
        return project_path

    def switch_project(self, project_name):
        if (self.projects_dir / project_name).exists():
            self.current_project = project_name
            self.current_module = None
            self.current_chat = None
            self._ensure_project_dirs()
            self._save_state()
            return True
        return False

    # --- Module management ---

    def list_modules(self):
        return self.get_project_config().get("modules", {})

    def add_local_module(self, module_name, desc=""):
        module_path = self.get_project_path() / "modules" / module_name
        module_path.mkdir(parents=True, exist_ok=True)
        config = self.get_project_config()
        config.setdefault("modules", {})[module_name] = {
            "type": "local",
            "desc": desc,
        }
        self.save_project_config(config)
        return module_path

    def add_linked_module(self, module_name, external_path, desc=""):
        config = self.get_project_config()
        config.setdefault("modules", {})[module_name] = {
            "type": "linked",
            "path": str(external_path),
            "desc": desc,
        }
        self.save_project_config(config)

    def switch_module(self, module_name):
        if module_name in self.list_modules():
            self.current_module = module_name
            self._save_state()
            return True
        return False

    def get_module_path(self, module_name=None):
        module_name = module_name or self.current_module
        if not module_name:
            return None
        info = self.list_modules().get(module_name)
        if not info:
            return None
        if info["type"] == "linked":
            return Path(info["path"])
        return self.get_project_path() / "modules" / module_name
