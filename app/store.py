from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote

from .config import DATA_FILE, RECORDS_FILE


class DataStore:
    def __init__(self, path: Path = DATA_FILE):
        self.raw = json.loads(Path(path).read_text(encoding="utf-8"))
        self.articles: list[dict] = self.raw.get("articles", [])
        self.by_title = {a["title"]: a for a in self.articles}
        self.by_display = {}
        for a in self.articles:
            label = a.get("display") or a["title"]
            self.by_display.setdefault(label, a["title"])
        self.aliases = self.raw.get("aliases") or {}
        self.scenarios = self.raw.get("scenarios") or []
        self.count = self.raw.get("count", len(self.articles))

    def canonical(self, value: str) -> str:
        s = str(value or "").strip()
        if not s:
            return ""
        if "/item/" in s:
            tail = s.split("/item/", 1)[1]
            tail = tail.split("?", 1)[0].split("#", 1)[0]
            s = unquote(tail.split("/", 1)[0])
        s = s.replace("_百度百科", "").strip()
        if s in self.by_title:
            return s
        if s in self.by_display:
            return self.by_display[s]
        alias = self.aliases.get(s)
        if alias and alias in self.by_title:
            return alias
        lower = s.lower()
        for a in self.articles:
            if a["title"].lower() == lower:
                return a["title"]
            if (a.get("display") or a["title"]).lower() == lower:
                return a["title"]
        return s

    def label(self, title: str) -> str:
        article = self.by_title.get(title)
        return (article.get("display") or title) if article else title

    def default_pool(self) -> list[str]:
        result, seen = [], set()
        for a in self.articles:
            label = a.get("display") or a["title"]
            if label not in seen:
                seen.add(label)
                result.append(label)
        return result

    def make_pool(self, raw: list[str] | None) -> list[tuple[str, str]]:
        entries = raw if raw and len(raw) >= 2 else self.default_pool()
        pool, seen = [], set()
        for value in entries:
            title = self.canonical(value)
            if not title or title in seen:
                continue
            seen.add(title)
            pool.append((title, self.label(title)))
        if len(pool) < 2:
            return [(a["title"], a.get("display") or a["title"]) for a in self.articles[:2]]
        return pool

    def random_pair(self, raw_pool: list[str] | None) -> tuple[str, str] | None:
        import random

        pool = self.make_pool(raw_pool)
        if len(pool) < 2:
            return None
        i = random.randrange(len(pool))
        j = random.randrange(len(pool) - 1)
        if j >= i:
            j += 1
        return pool[i][0], pool[j][0]

    def scenario(self, scenario_id: str | None) -> dict | None:
        for s in self.scenarios:
            if s.get("id") == scenario_id:
                return s
        return self.scenarios[0] if self.scenarios else None

    def scenario_labels(self, scenario: dict) -> tuple[str, str]:
        return self.label(scenario["start"]), self.label(scenario["target"])


class RecordStore:
    def __init__(self, path: Path = RECORDS_FILE):
        self.path = Path(path)
        self.data = self._load()

    def _load(self) -> dict:
        default = {"best": {"random": None, "fixed": {}}, "runs": []}
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                return default
            data.setdefault("best", {"random": None, "fixed": {}})
            data["best"].setdefault("random", None)
            data["best"].setdefault("fixed", {})
            data.setdefault("runs", [])
            return data
        except Exception:
            return default

    def save(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(self.path)
        except Exception:
            pass

    @property
    def best_random(self) -> int | None:
        return self.data["best"].get("random")

    def best_fixed(self, scenario_id: str | None) -> int | None:
        if not scenario_id:
            return None
        return self.data["best"].get("fixed", {}).get(scenario_id)

    def best_fixed_min(self) -> int | None:
        values = [v for v in self.data["best"].get("fixed", {}).values() if isinstance(v, int)]
        return min(values) if values else None

    @property
    def runs(self) -> list[dict]:
        return self.data.get("runs", [])

    def add(self, run: dict) -> bool:
        elapsed = int(run.get("elapsed_ms") or 0)
        key = run.get("scenario_id") if run.get("mode") == "fixed" else None
        prev = self.best_random if run.get("mode") == "random" else self.best_fixed(key)
        is_record = prev is None or elapsed < prev
        if is_record:
            if run.get("mode") == "random":
                self.data["best"]["random"] = elapsed
            elif key:
                self.data["best"]["fixed"][key] = elapsed
        entry = {
            "mode": run.get("mode"),
            "scenario_id": key,
            "start": run.get("start"),
            "target": run.get("target"),
            "start_label": run.get("start_label"),
            "target_label": run.get("target_label"),
            "elapsed": elapsed,
            "steps": int(run.get("steps") or 0),
            "is_record": is_record,
            "date": datetime.now().isoformat(timespec="seconds"),
        }
        self.data["runs"].insert(0, entry)
        self.data["runs"] = self.data["runs"][:20]
        self.save()
        return is_record

    def clear(self) -> None:
        self.data = {"best": {"random": None, "fixed": {}}, "runs": []}
        self.save()
