# core/template_loader.py
from pathlib import Path
from core.config import TEMPLATE_PATHS


class TemplateLoader:
    def __init__(self):
        self.style_dir = Path(TEMPLATE_PATHS["style"])
        self.cate_dir = Path(TEMPLATE_PATHS["categories"])
        self.prompt_dir = Path(TEMPLATE_PATHS["prompts"])

    def load_style(self, style_name="style_redbook"):
        f = self.style_dir / f"{style_name}.md"
        if f.exists():
            with open(f, "r", encoding="utf-8") as fp:
                return fp.read()
        return ""

    def load_categories(self):
        f = self.cate_dir / "content_categories.md"
        if f.exists():
            with open(f, "r", encoding="utf-8") as fp:
                return fp.read()
        return ""

    def load_prompt(self, prompt_name="prompt_rewrite_redbook"):
        f = self.prompt_dir / f"{prompt_name}.prompt"
        if f.exists():
            with open(f, "r", encoding="utf-8") as fp:
                return fp.read()
        return ""

    def list_styles(self):
        if self.style_dir.exists():
            return [f.stem for f in self.style_dir.glob("*.md")]
        return []

    def list_prompts(self):
        if self.prompt_dir.exists():
            return [f.stem for f in self.prompt_dir.glob("*.prompt")]
        return []
