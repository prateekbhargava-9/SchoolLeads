"""
Unit tests for the SchoolLeads tools.

These tests cover the non-LLM tool logic (storage, templates, logging)
without requiring an OpenAI API key or internet access.
"""

import csv
import os
import sys
import tempfile
import unittest

# Ensure project root is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import tools as tools_module
from tools import (
    EmailLogTool,
    EmailTemplateTool,
    LeadReaderTool,
    LeadStorageTool,
)


class TestLeadStorageTool(unittest.TestCase):
    """Tests for LeadStorageTool – saving and updating leads."""

    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp()
        self.leads_csv = os.path.join(self.tmp_dir, "leads_data.csv")
        # Redirect tool to temp CSV
        self._original_leads_csv = tools_module.LEADS_CSV
        tools_module.LEADS_CSV = self.leads_csv
        self.tool = LeadStorageTool()

    def tearDown(self):
        tools_module.LEADS_CSV = self._original_leads_csv

    def _read_csv(self):
        with open(self.leads_csv, newline="") as f:
            return list(csv.DictReader(f))

    def test_saves_new_lead(self):
        result = self.tool._run(
            "St. Mary's School|Bangalore|Principal John|john@stmarys.edu|9876543210|stmarys.edu|new|Test note"
        )
        self.assertIn("Saved", result)
        rows = self._read_csv()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["school_name"], "St. Mary's School")
        self.assertEqual(rows[0]["status"], "new")

    def test_updates_existing_lead(self):
        self.tool._run(
            "Delhi Public School|Delhi|Ms. Gupta|gupta@dps.edu|9000000001|dps.edu|new|Initial note"
        )
        result = self.tool._run(
            "Delhi Public School|Delhi|Ms. Gupta|gupta@dps.edu|9000000001|dps.edu|contacted|Sent email"
        )
        self.assertIn("Updated", result)
        rows = self._read_csv()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["status"], "contacted")

    def test_missing_fields_returns_error(self):
        result = self.tool._run("Only|Three|Fields")
        self.assertIn("Error", result)

    def test_multiple_leads_stored(self):
        self.tool._run("School A|City A|Contact A|a@a.com|111|a.com|new|note")
        self.tool._run("School B|City B|Contact B|b@b.com|222|b.com|new|note")
        rows = self._read_csv()
        self.assertEqual(len(rows), 2)


class TestLeadReaderTool(unittest.TestCase):
    """Tests for LeadReaderTool – filtering leads by status."""

    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp()
        self.leads_csv = os.path.join(self.tmp_dir, "leads_data.csv")
        self._original_leads_csv = tools_module.LEADS_CSV
        tools_module.LEADS_CSV = self.leads_csv
        self.storage = LeadStorageTool()
        self.reader = LeadReaderTool()
        # Seed some leads
        self.storage._run("School A|City|Contact|a@a.com|111|a.com|new|note")
        self.storage._run("School B|City|Contact|b@b.com|222|b.com|contacted|note")
        self.storage._run("School C|City|Contact|c@c.com|333|c.com|followed_up|note")

    def tearDown(self):
        tools_module.LEADS_CSV = self._original_leads_csv

    def test_filter_new(self):
        result = self.reader._run("new")
        self.assertIn("School A", result)
        self.assertNotIn("School B", result)

    def test_filter_contacted(self):
        result = self.reader._run("contacted")
        self.assertIn("School B", result)
        self.assertNotIn("School A", result)

    def test_filter_all(self):
        result = self.reader._run("all")
        self.assertIn("School A", result)
        self.assertIn("School B", result)
        self.assertIn("School C", result)

    def test_no_results_returns_message(self):
        result = self.reader._run("converted")
        self.assertIn("No leads found", result)


class TestEmailTemplateTool(unittest.TestCase):
    """Tests for EmailTemplateTool – generating outreach and follow-up emails."""

    def setUp(self):
        self.tool = EmailTemplateTool()

    def test_outreach_email_contains_school_name(self):
        result = self.tool._run("outreach|Modern High School|Mr. Singh|Kolkata")
        self.assertIn("Modern High School", result)
        self.assertIn("Kolkata", result)
        self.assertIn("Mindler", result)

    def test_followup_email_contains_school_name(self):
        result = self.tool._run("followup|Modern High School|Mr. Singh|Kolkata")
        self.assertIn("Modern High School", result)
        self.assertIn("follow", result.lower())

    def test_invalid_email_type_returns_error(self):
        result = self.tool._run("spam|School|Person|City")
        self.assertIn("Error", result)

    def test_missing_fields_returns_error(self):
        result = self.tool._run("outreach|OnlyOneField")
        self.assertIn("Error", result)

    def test_outreach_subject_line_present(self):
        result = self.tool._run("outreach|St. Xavier's|Ms. Sharma|Mumbai")
        self.assertIn("Subject:", result)

    def test_followup_subject_line_present(self):
        result = self.tool._run("followup|St. Xavier's|Ms. Sharma|Mumbai")
        self.assertIn("Subject:", result)


class TestEmailLogTool(unittest.TestCase):
    """Tests for EmailLogTool – appending email records to audit CSV."""

    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp()
        self.outreach_csv = os.path.join(self.tmp_dir, "outreach_log.csv")
        self.followup_csv = os.path.join(self.tmp_dir, "followup_log.csv")
        self._original_outreach_csv = tools_module.OUTREACH_LOG_CSV
        self._original_followup_csv = tools_module.FOLLOWUP_LOG_CSV
        tools_module.OUTREACH_LOG_CSV = self.outreach_csv
        tools_module.FOLLOWUP_LOG_CSV = self.followup_csv
        self.tool = EmailLogTool()

    def tearDown(self):
        tools_module.OUTREACH_LOG_CSV = self._original_outreach_csv
        tools_module.FOLLOWUP_LOG_CSV = self._original_followup_csv

    def _read_csv(self, path):
        with open(path, newline="") as f:
            return list(csv.DictReader(f))

    def test_logs_outreach_email(self):
        result = self.tool._run(
            "outreach|Test School|principal@test.edu|Mindler Program|Email body summary"
        )
        self.assertIn("Logged", result)
        rows = self._read_csv(self.outreach_csv)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["school_name"], "Test School")

    def test_logs_followup_email(self):
        result = self.tool._run(
            "followup|Test School|principal@test.edu|Follow Up|Follow-up summary"
        )
        self.assertIn("Logged", result)
        rows = self._read_csv(self.followup_csv)
        self.assertEqual(len(rows), 1)

    def test_multiple_emails_appended(self):
        self.tool._run("outreach|School A|a@a.com|Subject|Body")
        self.tool._run("outreach|School B|b@b.com|Subject|Body")
        rows = self._read_csv(self.outreach_csv)
        self.assertEqual(len(rows), 2)

    def test_missing_fields_returns_error(self):
        result = self.tool._run("outreach|OnlyTwo")
        self.assertIn("Error", result)


if __name__ == "__main__":
    unittest.main()
