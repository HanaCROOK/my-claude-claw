# core/skill_loader.py — 通用技能系统（JSON文件驱动）
import json
from pathlib import Path
from core.config import SKILLS_DIR
from core.project_manager import ProjectManager


class SkillLoader:
    def __init__(self, project_manager: ProjectManager):
        self.pm = project_manager
        self.global_skills_dir = SKILLS_DIR

    def _scan_skills(self):
        skills = {}
        if self.global_skills_dir.exists():
            for f in self.global_skills_dir.glob("*.json"):
                try:
                    with open(f, "r", encoding="utf-8") as fp:
                        skills[f.stem] = json.load(fp)
                except Exception:
                    pass
        project_skills = self.pm.get_project_path() / "skills"
        if project_skills.exists():
            for f in project_skills.glob("*.json"):
                try:
                    with open(f, "r", encoding="utf-8") as fp:
                        skills[f.stem] = json.load(fp)
                except Exception:
                    pass
        return skills

    def list_skills(self):
        return list(self._scan_skills().keys())

    def get_skill(self, skill_name):
        return self._scan_skills().get(skill_name)

    def create_skill(self, name, description, prompt_template="", input_desc="", output_desc=""):
        skill_data = {
            "name": name,
            "description": description,
            "input": input_desc or "待处理的内容",
            "output": output_desc or "处理后的结果",
            "prompt": prompt_template or f"请执行以下任务：{description}\n\n输入内容：\n{{{{content}}}}",
        }
        self.global_skills_dir.mkdir(parents=True, exist_ok=True)
        path = self.global_skills_dir / f"{name}.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(skill_data, f, ensure_ascii=False, indent=2)
        return str(path)

    def build_skill_prompt(self, skill_name, input_data):
        skill = self.get_skill(skill_name)
        if not skill:
            return {"error": f"Skill '{skill_name}' not found"}

        prompt = skill.get("prompt", "")
        if isinstance(input_data, dict):
            for key, value in input_data.items():
                prompt = prompt.replace(f"{{{{{key}}}}}", str(value))

        return {
            "skill": skill_name,
            "description": skill.get("description", ""),
            "prompt": prompt,
        }
