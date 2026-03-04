# core/knowledge_base.py
import json
from pathlib import Path
from datetime import datetime
from core.config import LIBRARY_DIR, KNOWLEDGE_EXTENSIONS
from core.project_manager import ProjectManager


class KnowledgeBase:
    def __init__(self, project_manager: ProjectManager):
        self.pm = project_manager
        self.global_library = LIBRARY_DIR
        self.global_library.mkdir(parents=True, exist_ok=True)

    @property
    def project_knowledge_dir(self):
        return self.pm.get_project_path() / "knowledge"

    # --- Index I/O ---

    def _index_path(self, scope="project"):
        if scope == "global":
            return self.global_library / "index.json"
        return self.project_knowledge_dir / "index.json"

    def load_index(self, scope="project"):
        p = self._index_path(scope)
        if p.exists():
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f)
        return {"articles": []}

    def save_index(self, index_data, scope="project"):
        p = self._index_path(scope)
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(index_data, f, ensure_ascii=False, indent=2)

    # --- CRUD ---

    def add_article(self, file_path, lang="zh", style_tags=None,
                    keywords=None, summary="", scope="project"):
        """
        keywords format: {"zh": ["关键词"], "ja": ["キーワード"], "en": ["keyword"]}
        """
        file_path = Path(file_path)
        if not file_path.exists():
            return {"error": f"File not found: {file_path}"}

        index = self.load_index(scope)
        existing = [a["path"] for a in index["articles"]]
        if str(file_path) in existing:
            return {"status": "already_exists", "path": str(file_path)}

        entry = {
            "path": str(file_path),
            "filename": file_path.name,
            "lang": lang,
            "style_tags": style_tags or [],
            "keywords": keywords or {},
            "summary": summary,
            "added_at": datetime.now().isoformat(),
        }
        index["articles"].append(entry)
        self.save_index(index, scope)
        return {"status": "ok", "entry": entry}

    def list_all(self, scope="project"):
        return self.load_index(scope).get("articles", [])

    # --- Search ---

    def search(self, query_keywords, lang=None, style=None, scope="both"):
        results = []
        scopes = []
        if scope in ("project", "both"):
            scopes.append("project")
        if scope in ("global", "both"):
            scopes.append("global")

        for s in scopes:
            for article in self.load_index(s).get("articles", []):
                if style and style not in article.get("style_tags", []):
                    continue

                score = self._match_score(query_keywords, article)
                if score > 0:
                    results.append({"article": article, "score": score, "scope": s})

        results.sort(key=lambda x: x["score"], reverse=True)
        return results

    def _match_score(self, query_keywords, article):
        all_kw = []
        kw_dict = article.get("keywords", {})
        if isinstance(kw_dict, dict):
            for kw_list in kw_dict.values():
                all_kw.extend(kw_list)
        elif isinstance(kw_dict, list):
            all_kw = kw_dict

        score = 0.0
        for qk in query_keywords:
            ql = qk.lower()
            for ak in all_kw:
                if ql in ak.lower() or ak.lower() in ql:
                    score += 1.0
            if ql in article.get("summary", "").lower():
                score += 0.5
            if ql in article.get("filename", "").lower():
                score += 0.3

        return score

    # --- RAG write-back ---

    def write_back(self, filename, data, scope="project"):
        target = self.global_library if scope == "global" else self.project_knowledge_dir
        target.mkdir(parents=True, exist_ok=True)
        path = target / filename
        with open(path, "w", encoding="utf-8") as f:
            if isinstance(data, (dict, list)):
                json.dump(data, f, ensure_ascii=False, indent=2)
            else:
                f.write(str(data))
        return {"status": "ok", "path": str(path)}
