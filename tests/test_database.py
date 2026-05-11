import unittest
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from face_login.database import Database


class DatabaseTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_root = ROOT / ".tmp-tests"
        self.temp_root.mkdir(exist_ok=True)
        self.db_path = self.temp_root / "test_database.db"
        self.db_path.unlink(missing_ok=True)
        self.db = Database(self.db_path)

    def tearDown(self) -> None:
        self.db_path.unlink(missing_ok=True)

    def test_create_user_normalizes_username(self) -> None:
        user = self.db.create_user("  Alice  ", "Alice Sharma")

        self.assertEqual(user.username, "alice")
        self.assertTrue(user.is_active)
        self.assertEqual(self.db.get_user_by_username("ALICE").id, user.id)

    def test_duplicate_user_is_rejected(self) -> None:
        self.db.create_user("alice", "Alice Sharma")

        with self.assertRaises(ValueError):
            self.db.create_user("alice", "Alice Sharma")

    def test_login_log_is_recorded(self) -> None:
        user = self.db.create_user("alice", "Alice Sharma")
        self.db.record_login(
            status="GRANTED",
            user_id=user.id,
            username=user.username,
            confidence=42.5,
            message="Authorized user recognized.",
        )

        logs = self.db.list_recent_logs()
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0].status, "GRANTED")
        self.assertEqual(logs[0].username, "alice")
        self.assertEqual(logs[0].confidence, 42.5)


if __name__ == "__main__":
    unittest.main()
