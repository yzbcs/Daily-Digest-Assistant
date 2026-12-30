import unittest
from datetime import date
from unittest.mock import patch

from fetchers.arxiv_rss import fetch_rss_papers
from fetchers.paper_topics import matched_topics
from llm.filter_and_summarize import filter_and_summarize_papers


class TopicTests(unittest.TestCase):
    def test_llm_rl(self):
        for title in ("RL for LLMs", "Reinforcement learning for large language models",
                      "RLVR for Qwen3", "GRPO for LLM agents", "RLHF for language models"):
            self.assertEqual(matched_topics(title, "", ["RL"], True), ["RL"], title)

    def test_unrelated_or_physical(self):
        for title in ("RL for games", "RL for embodied LLM agents",
                      "Autonomous driving with LLMs", "Self-driving cars using GPT-4",
                      "LLM agent for robot control", "Vision-language-action model with LLM"):
            self.assertFalse(matched_topics(title, "SFT and RL", ["SFT", "RL"], True), title)
        self.assertFalse(matched_topics("LLM", "early world URL", ["RL"], True))
        self.assertFalse(matched_topics("RL with LLMs", "Applied to robotic manipulation", ["RL"], True))

    @patch("fetchers.arxiv_rss.requests.get")
    def test_feed(self, get):
        items = "".join(f"""<item><title>LLM reasoning</title>
            <link>https://arxiv.org/abs/{pid}</link><arxiv:announce_type>{kind}</arxiv:announce_type>
            <description>Announce Type: {kind}
Abstract: {abstract}</description><category>{cat}</category></item>"""
            for pid, kind, cat, abstract in [
                ("1v1", "new", "cs.CL", "RL"), ("1", "cross", "cs.AI", "RL"),
                ("2", "replace", "cs.CL", "RL"), ("3", "new", "cs.CL", "RL for robots"),
                ("4", "cross", "cs.CL", "supervised fine-tuning")])
        get.return_value.content = f"""<rss xmlns:arxiv="urn:arxiv"><channel>
          <pubDate>Tue, 29 Dec 2026 00:00:00 -0500</pubDate>{items}</channel></rss>""".encode()
        args = (["RL", "SFT"], ["cs.AI", "cs.CL"], 10)
        papers = fetch_rss_papers(*args, date(2026, 12, 28), True)
        self.assertEqual(get.call_count, 1)
        self.assertEqual([p["id"] for p in papers], ["1", "4"])
        self.assertEqual(papers[0]["categories"], ["cs.CL", "cs.AI"])
        self.assertEqual(papers[1]["matched_keywords"], ["SFT"])
        with self.assertRaises(ValueError):
            fetch_rss_papers(*args, date(2026, 12, 27), True)

    @patch("llm.filter_and_summarize._call_llm")
    def test_no_forced_picks(self, call):
        for raw in ('[{"id":"p","score":1}]', '[]', 'invalid'):
            call.return_value = raw
            papers = [{"id": "p", "title": "LLM RL", "abstract": "RL"}]
            self.assertEqual(filter_and_summarize_papers(
                papers, ["RL"], 10, "test", "test", llm_only=True), [])

    def test_backup_applies_same_scope(self):
        import os
        import main
        from datetime import datetime
        from unittest.mock import mock_open
        candidates = [{"title": title, "abstract": "RL with LLMs"} for title in
                      ["Reasoning", "Autonomous driving", "Embodied planning"]]
        with patch.dict(os.environ, LLM_API_KEY="test", XHS_COOKIE=""), \
             patch.object(main, "load_config", return_value={
                 "llm_only": True, "categories": ["cs.CL"], "keywords": ["RL"]}), \
             patch.object(main, "datetime") as clock, \
             patch.object(main, "fetch_rss_papers", side_effect=ValueError("stale")), \
             patch.object(main, "fetch_semantic_scholar_papers", return_value=candidates), \
             patch.object(main, "render_email", return_value="preview") as render, \
             patch("builtins.open", mock_open()):
            clock.now.return_value = main.ET.localize(datetime(2026, 12, 29, 7))
            main.main(dry_run=True)
            self.assertEqual([p["title"] for p in render.call_args.args[0]], ["Reasoning"])
