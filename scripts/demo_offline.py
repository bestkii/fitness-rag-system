"""Exercise the local Xiaohongshu workflow with fictional data and no network."""

from __future__ import annotations

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fitness_rag.content import ContentAgent
from fitness_rag.drafts import DraftNotApprovedError, DraftStore
from fitness_rag.research import ResearchService
from fitness_rag.xiaohongshu import normalize_notes


class FixtureSearch:
    """Return overlapping records so the real research service has to deduplicate."""

    def search(self, query: str, count: int) -> list[dict]:
        results = [
            {
                "title": "Example exercise log",
                "url": "https://example.org/demo/log",
                "description": "示例记录只列出训练日期，未说明每次训练的时长。",
            }
        ]
        if "systematic review" in query:
            results.append(
                {
                    "title": "Example measurement protocol",
                    "url": "https://example.org/demo/method",
                    "description": "示例方案请记录者区分训练时长和休息时长。",
                }
            )
        return results[:count]


class OfflineAgent(ContentAgent):
    @property
    def generation_mode(self) -> str:
        # Never use a configured model or credentials during this replay.
        return "template"


def run_demo() -> str:
    notes = normalize_notes(
        "力量训练",
        [
            {"url": "/explore/demo01", "title": "力量训练日志中的组间休息记录"},
            {"url": "/explore/demo01?from=feed", "title": "Duplicate result"},
        ],
    )
    agent = OfflineAgent(ResearchService(FixtureSearch()))
    draft = agent.create_draft(notes[0].title)
    with TemporaryDirectory() as directory:
        store = DraftStore(Path(directory))
        store.save(draft)
        try:
            store.export_text(draft["id"])
        except DraftNotApprovedError:
            pass
        else:
            raise RuntimeError("The draft was exportable before approval.")

        # Simulate a reviewer only on our temporary, fictional draft.
        store.approve(draft["id"])
        text_pack = store.export_text(draft["id"])

    research = draft["research"]
    return "\n".join(
        [
            "OFFLINE DEMO | Fictional examples | No external requests or posts",
            f"Unique topics: {len(notes)}",
            *[f"Query: {query}" for query in research["queries"]],
            f"Unique sources: {len(research['sources'])}",
            *[f"Review flag: {flag}" for flag in draft["review"]["flags"]],
            "Export before approval: blocked",
            "Export after simulated approval (sample copy only):",
            "",
            text_pack,
        ]
    )


if __name__ == "__main__":
    print(run_demo())
