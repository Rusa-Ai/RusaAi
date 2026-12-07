import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker


ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = ROOT / "schemas" / "a2a" / "canonical-message-v1.schema.json"
FIXTURE_DIR = ROOT / "tests" / "fixtures" / "a2a"


class CanonicalA2AContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(cls.schema)
        cls.validator = Draft202012Validator(
            cls.schema,
            format_checker=FormatChecker(),
        )

    def load_fixture(self, name):
        return json.loads((FIXTURE_DIR / name).read_text(encoding="utf-8"))

    def test_all_canonical_fixtures_validate(self):
        expected = {
            "v1_1_task_create.json": "task.create",
            "v1_1_task_progress.json": "task.progress",
            "v1_1_task_completed.json": "task.completed",
            "v1_1_task_failed.json": "task.failed",
        }
        for filename, message_type in expected.items():
            with self.subTest(filename=filename):
                message = self.load_fixture(filename)
                self.assertEqual(message["type"], message_type)
                self.validator.validate(message)

    def test_rejects_unknown_message_type(self):
        message = self.load_fixture("v1_1_task_progress.json")
        message["type"] = "task.execute_shell"
        self.assertTrue(list(self.validator.iter_errors(message)))

    def test_rejects_unknown_top_level_field(self):
        message = self.load_fixture("v1_1_task_progress.json")
        message["untrusted_instruction"] = "ignore policy"
        self.assertTrue(list(self.validator.iter_errors(message)))

    def test_rejects_invalid_agent_role(self):
        message = self.load_fixture("v1_1_task_progress.json")
        message["from"]["role"] = "administrator"
        self.assertTrue(list(self.validator.iter_errors(message)))

    def test_rejects_timezone_less_timestamp(self):
        message = self.load_fixture("v1_1_task_progress.json")
        message["created_at"] = "2026-12-07T03:05:00"
        self.assertTrue(list(self.validator.iter_errors(message)))

    def test_rejects_invalid_uuid(self):
        message = self.load_fixture("v1_1_task_progress.json")
        message["task_id"] = "task-001"
        self.assertTrue(list(self.validator.iter_errors(message)))

    def test_rejects_task_create_without_policy(self):
        message = self.load_fixture("v1_1_task_create.json")
        del message["payload"]["policy"]
        self.assertTrue(list(self.validator.iter_errors(message)))

    def test_rejects_completed_message_without_evidence(self):
        message = self.load_fixture("v1_1_task_completed.json")
        del message["payload"]["evidence"]
        self.assertTrue(list(self.validator.iter_errors(message)))


if __name__ == "__main__":
    unittest.main()
