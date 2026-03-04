# core/batch_processor.py — 通用批量处理器
import json
from pathlib import Path
from core.project_manager import ProjectManager


class BatchProcessor:
    def __init__(self, project_manager: ProjectManager, sop_runner=None):
        self.pm = project_manager
        self.sr = sop_runner

    def scan_input_files(self, input_dir=None, extensions=None):
        if input_dir is None:
            input_dir = self.pm.get_project_path() / "input"
        input_dir = Path(input_dir)
        if not input_dir.exists():
            return []
        exts = extensions or [".txt", ".md", ".html"]
        files = []
        for ext in exts:
            files.extend(input_dir.glob(f"*{ext}"))
        return sorted(files)

    def process_all(self, sop_name, input_dir=None):
        files = self.scan_input_files(input_dir)
        if not files:
            return {"status": "no files found", "count": 0, "results": []}

        results = []
        for f in files:
            with open(f, "r", encoding="utf-8") as fp:
                content = fp.read()

            if self.sr:
                prompts = self.sr.generate_sop_prompts(sop_name, {"input": content})
            else:
                prompts = {"file": f.name, "preview": content[:200]}

            results.append({"file": f.name, "prompts": prompts})

        return {"status": "ok", "count": len(results), "results": results}
