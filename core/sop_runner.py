# core/sop_runner.py — SOP执行引擎
import json
from pathlib import Path
from core.config import WORKFLOWS_DIR
from core.project_manager import ProjectManager


class SOPRunner:
    def __init__(self, project_manager: ProjectManager, skill_loader=None):
        self.pm = project_manager
        self.global_sop_dir = WORKFLOWS_DIR
        self.skill_loader = skill_loader

    def load_sop(self, sop_name):
        for sop_dir in [self.global_sop_dir,
                        self.pm.get_project_path() / "workflows"]:
            sop_file = sop_dir / f"{sop_name}.json"
            if sop_file.exists():
                with open(sop_file, "r", encoding="utf-8") as f:
                    return json.load(f)
        return None

    def list_sops(self):
        sops = []
        if self.global_sop_dir.exists():
            for f in self.global_sop_dir.glob("*.json"):
                sops.append({"name": f.stem, "scope": "global"})
        project_dir = self.pm.get_project_path() / "workflows"
        if project_dir.exists():
            for f in project_dir.glob("*.json"):
                sops.append({"name": f.stem, "scope": "project"})
        return sops

    def generate_sop_prompts(self, sop_name, input_data):
        sop = self.load_sop(sop_name)
        if not sop:
            return {"error": f"SOP '{sop_name}' not found"}

        result = {"sop": sop["name"], "desc": sop.get("desc", ""), "steps": []}

        for step in sop["steps"]:
            skill_name = step["skill"]
            if self.skill_loader:
                skill_result = self.skill_loader.build_skill_prompt(skill_name, input_data)
                prompt_text = skill_result.get("prompt", f"[skill {skill_name} not found]")
            else:
                prompt_text = f"Execute skill: {skill_name}"

            result["steps"].append({
                "step": step["step"],
                "skill": skill_name,
                "desc": step.get("desc", ""),
                "prompt": prompt_text,
            })

        return result
