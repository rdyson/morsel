import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from poll_inbox import poll_once


class PollInboxTests(unittest.TestCase):
    @patch("poll_inbox.scrape_url")
    @patch("poll_inbox.AgentMail")
    def test_count_only_new_articles_but_process_duplicate_messages(self, client, scrape):
        config = {"agentmail": {"api_key": "test", "email_address": "inbox@example.org"}}
        with TemporaryDirectory() as tmp, patch("poll_inbox.get_data_dir", return_value=Path(tmp)):
            messages = client.return_value.inboxes.messages
            item = SimpleNamespace(message_id="id", labels=[], subject="Links", from_="reader@example.org")
            messages.list.return_value.messages = [item]
            scrape.side_effect = lambda url: {"url": url, "title": "Article", "content": "Text"}
            messages.get.return_value.text = "https://example.org/a"
            self.assertEqual(poll_once(config), 1)

            messages.update.reset_mock()
            self.assertEqual(poll_once(config), 0)
            messages.update.assert_called_once_with("inbox@example.org", "id", add_labels=["processed"])

            messages.get.return_value.text += " https://example.org/b"
            self.assertEqual(poll_once(config), 1)
            articles = json.loads((Path(tmp) / "queue" / "articles.json").read_text())
            self.assertEqual(len(articles), 2)
