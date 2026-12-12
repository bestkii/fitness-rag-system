from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fitness_rag.drafts import DraftNotApprovedError, DraftStore
from scripts.demo_offline import run_demo


class ExportTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.store = DraftStore(Path(directory.name))
        self.draft = {
            "id": "12345678-0000-0000-0000-000000000001",
            "status": "draft",
            "review": {"approved_at": None},
            "content": {
                "title": "训练记录",
                "body": "示例 [S1]",
                "hashtags": ["记录"],
                "carousel": [
                    {"heading": f"标题{i}", "copy": f"文案{i}"} for i in range(1, 6)
                ],
            },
            "research": {
                "sources": [{"title": "Sample", "url": "https://example.org/demo"}]
            },
        }

    def test_only_approved_drafts_export_all_cards_in_order(self):
        draft_id = self.store.save(self.draft)["id"]
        with self.assertRaises(DraftNotApprovedError):
            self.store.export_text(draft_id)
        self.store.approve(draft_id)
        exported = self.store.export_text(draft_id)
        cards = "\n\n".join(f"{i}. 标题{i}\n文案{i}" for i in range(1, 6))
        self.assertIn(f"示例 [S1]\n\n#记录\n\n图文卡片文案\n{cards}\n\n", exported)
        self.assertIn("[S1] Sample — https://example.org/demo", exported)
        self.assertEqual(exported, self.store.export_text(draft_id))

    def test_existing_text_only_draft_still_exports(self):
        del self.draft["content"]["carousel"]
        draft_id = self.store.save(self.draft)["id"]
        self.store.approve(draft_id)
        exported = self.store.export_text(draft_id)
        self.assertNotIn("图文卡片文案", exported)
        self.assertIn("审核状态：approved", exported)


class OfflineDemoTests(unittest.TestCase):
    def test_replay_never_uses_a_configured_model_or_network(self):
        with (
            patch.dict(os.environ, {"CONTENT_API_KEY": "test-only"}),
            patch("socket.socket.connect", side_effect=AssertionError("Network access")),
            patch("fitness_rag.content.ContentAgent._llm_draft") as generate,
        ):
            result = run_demo()
            generate.assert_not_called()
        self.assertIn("Unique topics: 1", result)
        self.assertEqual(result.count("Query: "), 2)
        self.assertIn("Unique sources: 2", result)
        self.assertIn("Review flag:", result)
        self.assertIn("Export before approval: blocked", result)
        self.assertIn("Export after simulated approval", result)
        self.assertIn("5. 来源与边界", result)
        self.assertNotIn("xiaohongshu.com", result)


if __name__ == "__main__":
    unittest.main()
