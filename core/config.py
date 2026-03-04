# core/config.py — 集中配置，支持便携化部署
import json
from pathlib import Path

CODE_DIR = Path(__file__).parent.parent  # 代码目录（git 管理）

_settings_file = CODE_DIR / "settings.json"
_settings = {}
if _settings_file.exists():
    with open(_settings_file, "r", encoding="utf-8") as f:
        _settings = json.load(f)

_data_root_raw = _settings.get("data_root", "./")
if _data_root_raw in ("./", ".", ""):
    DATA_ROOT = CODE_DIR
else:
    DATA_ROOT = Path(_data_root_raw)

WORKSPACE_ROOT = Path(_settings.get("workspace_root", str(CODE_DIR.parent)))
AGENT_TRANSCRIPTS = Path(_settings.get("agent_transcripts", ""))

# 代码侧目录（随 git 走）
GLOBAL_DIR = CODE_DIR / "00_GLOBAL"
MEMORY_DIR = GLOBAL_DIR / "memory"
SKILLS_DIR = GLOBAL_DIR / "skills"
LIBRARY_DIR = GLOBAL_DIR / "library"
WORKFLOWS_DIR = GLOBAL_DIR / "workflows"
TEMPLATES_DIR = GLOBAL_DIR / "templates"

# 数据侧目录（可指向移动硬盘）
PROJECTS_DIR = DATA_ROOT / "projects"
BASE_DIR = DATA_ROOT  # 兼容已有代码中对 BASE_DIR 的引用

TEMPLATE_PATHS = {
    "style": TEMPLATES_DIR / "style",
    "categories": TEMPLATES_DIR / "categories",
    "prompts": TEMPLATES_DIR / "prompts",
}

DEFAULT_PROJECT = "project_content_creation"
CONTEXT_MAX_TOKENS = 256000

KNOWLEDGE_EXTENSIONS = [".md", ".txt", ".html", ".pdf", ".json"]
SUPPORTED_LANGS = ["zh", "ja", "en"]
