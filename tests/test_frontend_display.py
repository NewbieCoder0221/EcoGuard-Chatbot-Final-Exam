import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "web" / "index.html").read_text(encoding="utf-8")


class FrontendDisplayTests(unittest.TestCase):
    def test_no_suggested_questions_or_topic_starters_are_present(self):
        for marker in (
            "const STARTERS",
            "function makeChips",
            'className = "chip"',
            'className = "chips"',
            "Sample questions to try",
            "Choose a topic area, then write your own question",
        ):
            self.assertNotIn(marker, HTML)

    def test_welcome_state_keeps_only_general_introduction(self):
        self.assertIn("Kumusta! I'm EcoGuard.", HTML)
        self.assertIn("Ask your own questions about Philippine forests", HTML)

    def test_message_input_remains_available_without_suggestions(self):
        self.assertIn('id="input"', HTML)
        self.assertIn('id="send"', HTML)
        self.assertIn('id="form"', HTML)

    def test_execution_status_is_preserved_without_showing_tool_names(self):
        self.assertIn('m.status === "model_error"', HTML)
        self.assertIn('m.status === "recovered"', HTML)
        self.assertIn('m.status === "partial"', HTML)
        self.assertIn('m.status === "blocked"', HTML)
        self.assertNotIn('Tools used:', HTML)
        self.assertNotIn('m.tools', HTML)
        self.assertNotIn('data.tools', HTML)

    def test_previous_chat_and_migration_features_remain(self):
        self.assertIn('id="migration-dialog"', HTML)
        self.assertIn('id="clear-history"', HTML)
        self.assertIn('ecoguard_chats_v', HTML)


if __name__ == "__main__":
    unittest.main()
