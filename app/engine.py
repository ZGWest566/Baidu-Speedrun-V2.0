from __future__ import annotations

import re
import time

from .store import DataStore, RecordStore


class GameEngine:
    def __init__(self, data: DataStore, records: RecordStore):
        self.data = data
        self.records = records
        self.run: dict | None = None

    # ---------------- 开始 ----------------

    def start(self, mode: str, scenario_id: str | None = None, pool_raw: list[str] | None = None) -> dict:
        if mode == "fixed":
            scenario = self.data.scenario(scenario_id)
            if not scenario:
                raise ValueError("没有可用的固定关卡")
            start, target = scenario["start"], scenario["target"]
            run = {
                "mode": "fixed",
                "scenario_id": scenario.get("id"),
                "difficulty": scenario.get("difficulty"),
                "distance": scenario.get("distance"),
            }
        else:
            pair = self.data.random_pair(pool_raw)
            if not pair:
                raise ValueError("随机词条池至少需要 2 个词条")
            start, target = pair
            run = {"mode": "random", "scenario_id": None, "difficulty": None, "distance": None}

        run.update({
            "start": start,
            "target": target,
            "start_label": self.data.label(start),
            "target_label": self.data.label(target),
            "path": [],
            "cursor": 0,
            "steps": 0,
            "status": "loading",
            "started_at": None,
            "elapsed_ms": 0,
            "finished_at": None,
            "is_record": False,
            "notice": "",
        })
        self.run = run
        return run

    def restart(self, pool_raw: list[str] | None = None) -> dict:
        if not self.run:
            raise ValueError("没有可重开的一局")
        mode = self.run.get("mode")
        return self.start(mode, self.run.get("scenario_id"), pool_raw)

    def abandon(self) -> None:
        if self.run and self.run.get("status") in ("loading", "active"):
            self.run["status"] = "abandoned"

    # ---------------- 页面到达 ----------------

    def on_article(self, title: str, url: str = "") -> dict:
        run = self.run
        if not run or run.get("status") not in ("loading", "active"):
            return {"type": "ignored"}

        title = self.clean_title(title)
        if not title:
            return {"type": "ignored"}

        if self.is_blocked(title):
            run["notice"] = "百度百科返回了验证/错误页，请在页面中完成验证后刷新"
            return {"type": "blocked", "title": title, "run": run}

        canonical = self.data.canonical(title) or title
        run["notice"] = ""
        now = time.monotonic()

        if run["status"] == "loading":
            run["status"] = "active"
            run["started_at"] = now
            run["path"] = [{
                "title": canonical,
                "label": self.data.label(canonical),
                "url": url,
                "at": 0,
            }]
            run["cursor"] = 0
        else:
            last_index = len(run["path"]) - 1
            existing = next((i for i, p in enumerate(run["path"]) if p["title"] == canonical), None)
            if existing is not None and existing < last_index:
                # 返回/回退到已有词条：回退路径
                run["path"] = run["path"][:existing + 1]
                run["path"][existing]["url"] = url or run["path"][existing]["url"]
                run["cursor"] = existing
            elif existing == last_index:
                run["path"][last_index]["url"] = url or run["path"][last_index]["url"]
                run["cursor"] = last_index
            else:
                run["path"].append({
                    "title": canonical,
                    "label": self.data.label(canonical),
                    "url": url,
                    "at": max(0, int((now - (run["started_at"] or now)) * 1000)),
                })
                run["cursor"] = len(run["path"]) - 1

        run["steps"] = max(0, int(run.get("cursor") or 0))

        if self.is_target(canonical, run):
            self.finish()
            return {"type": "won", "run": run, "title": canonical}

        return {
            "type": "started" if run["path"] and len(run["path"]) == 1 else "step",
            "run": run,
            "title": canonical,
        }

    # ---------------- 结算 ----------------

    def finish(self) -> None:
        run = self.run
        if not run or run.get("status") == "won":
            return
        now = time.monotonic()
        run["finished_at"] = now
        run["elapsed_ms"] = max(0, int((now - run["started_at"]) * 1000)) if run.get("started_at") else 0
        run["status"] = "won"
        run["steps"] = max(0, int(run.get("cursor") or 0))
        run["is_record"] = self.records.add(run)

    def elapsed_ms(self) -> int:
        run = self.run
        if not run:
            return 0
        if run.get("status") == "won":
            return int(run.get("elapsed_ms") or 0)
        if run.get("status") == "active" and run.get("started_at"):
            return max(0, int((time.monotonic() - run["started_at"]) * 1000))
        return 0

    def timer_text(self) -> str:
        return format_time(self.elapsed_ms())

    # ---------------- 工具 ----------------

    def is_target(self, canonical: str, run: dict) -> bool:
        if canonical == run.get("target"):
            return True
        if self.data.label(canonical) == run.get("target_label"):
            return True
        return canonical == run.get("target_label")

    @staticmethod
    def clean_title(title: str) -> str:
        text = str(title or "").strip()
        text = re.sub(r"\s+", " ", text)
        text = text.replace("_百度百科", "").strip()
        return text

    @staticmethod
    def is_blocked(title: str) -> bool:
        return any(x in title for x in ("百度安全验证", "安全验证", "百度百科错误页", "页面不存在", "404"))

    def path_items(self) -> list[dict]:
        return list(self.run.get("path", [])) if self.run else []


def format_time(ms: int) -> str:
    ms = max(0, int(ms))
    cs = (ms // 10) % 100
    total = ms // 1000
    s = total % 60
    m = (total // 60) % 60
    h = total // 3600
    if h:
        return f"{h}:{m:02d}:{s:02d}.{cs:02d}"
    return f"{m:02d}:{s:02d}.{cs:02d}"
