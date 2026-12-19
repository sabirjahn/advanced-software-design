# test_tables.py
"""P14: who may touch which table - the line lint-imports cannot see, because SQL is only text to it.

Two rules: only Notifications touches notifications.emails, and Notifications touches only its own schema.

Run them with the other tests from the hotel-booking folder:  python -m unittest -v
"""
import ast
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).parent
NOTIFICATIONS = ROOT / "hotel_booking" / "notifications"
CODE = [ROOT / "main.py", *sorted((ROOT / "hotel_booking").rglob("*.py"))]

# The name, but not inside a longer dotted path such as an import.
EMAILS = re.compile(r"(?<![\w.])notifications\.emails\b")
# A table in the app's SQL: keywords are written in capitals and table names in small letters.
TABLE = re.compile(r"\b(?:FROM|JOIN|INTO|UPDATE|TABLE)\s+([a-z_][a-z0-9_.]*)")


class TableOwnershipTests(unittest.TestCase):
    def test_only_notifications_touches_its_emails_table(self) -> None:
        # Any mention counts, a comment too: nobody else has a reason to name the table.
        offenders = [path.relative_to(ROOT).as_posix() for path in CODE
                     if NOTIFICATIONS not in path.parents and EMAILS.search(path.read_text(encoding="utf-8"))]
        self.assertEqual([], offenders, "Only Notifications may touch notifications.emails")

    def test_notifications_touches_only_its_own_schema(self) -> None:
        # The strings, not the file text: that is where the SQL is.
        tables = [(path.relative_to(ROOT).as_posix(), table)
                  for path in CODE if NOTIFICATIONS in path.parents
                  for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
                  if isinstance(node, ast.Constant) and isinstance(node.value, str)
                  for table in TABLE.findall(node.value)]
        self.assertTrue(tables, "the search found no SQL in Notifications, so this rule checks nothing")
        offenders = [(file, table) for file, table in tables if not table.startswith("notifications.")]
        self.assertEqual([], offenders, "Notifications may touch only the notifications schema")


if __name__ == "__main__":
    unittest.main()
