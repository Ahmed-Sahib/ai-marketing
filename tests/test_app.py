"""Streamlit's own test runtime exercises every page without a browser."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from src.data import ARTIFACTS, ROOT
from src.storage import save_campaign as real_save_campaign
from src.agent import run_marketing_agent as real_agent


@unittest.skipUnless((ARTIFACTS / "metadata.json").exists(), "Build artifacts first")
class DashboardTests(unittest.TestCase):
    def test_every_page_renders(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
        self.assertFalse(app.exception, str(app.exception))
        for page in ["Overview", "Customer segments", "Audience & products", "Creative studio", "Campaign simulator", "Report & exports"]:
            app.sidebar.radio[0].set_value(page).run()
            self.assertFalse(app.exception, f"{page}: {app.exception}")

    def test_agent_workspace_builds_from_brief(self):
        with tempfile.TemporaryDirectory() as directory:
            def build_in_test_directory(*args):
                return real_agent(*args[:5], Path(directory) / "runs", Path(directory) / "test.sqlite")
            with patch("src.agent.run_marketing_agent", side_effect=build_in_test_directory):
                app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
                app.text_input[0].set_value("A test brief")
                app.button[0].click().run()
                self.assertFalse(app.exception, str(app.exception))
                self.assertTrue(app.success)
                plan, folder, summary = app.session_state["agent_result"]
                self.assertEqual(plan["brief"]["name"], "A test brief")
                self.assertEqual(summary.impressions.sum(), 50000)
                self.assertTrue((folder / "campaign_plan.md").exists())

    def test_simulator_submission_and_zero_budget(self):
        with tempfile.TemporaryDirectory() as directory:
            def save_in_test_database(_path, *args):
                return real_save_campaign(Path(directory) / "test.sqlite", *args)
            with patch("src.storage.save_campaign", side_effect=save_in_test_database):
                app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
                app.sidebar.radio[0].set_value("Campaign simulator").run()
                app.button[0].click().run()
                self.assertFalse(app.exception, str(app.exception))
                self.assertTrue(app.success)
                responses = app.session_state["campaign"][0]
                self.assertEqual(responses.impressions.sum(), 50000)
                app.number_input[0].set_value(0.0)
                app.button[0].click().run()
                self.assertFalse(app.exception, str(app.exception))
                self.assertEqual(app.session_state["campaign"][0].impressions.sum(), 0)


if __name__ == "__main__":
    unittest.main()
