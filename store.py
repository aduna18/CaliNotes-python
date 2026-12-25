"""SQLite storage and grouping. One page per calendar day."""
import sqlite3
from datetime import date, timedelta


class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS pages (day TEXT PRIMARY KEY, text TEXT NOT NULL)")

    def get(self, day):
        row = self.db.execute("SELECT text FROM pages WHERE day=?", (day.isoformat(),)).fetchone()
        return row[0] if row else ""

    def save(self, day, text):
        with self.db:  # commits immediately
            if text.strip():
                self.db.execute("INSERT OR REPLACE INTO pages VALUES (?,?)", (day.isoformat(), text))
            else:
                self.db.execute("DELETE FROM pages WHERE day=?", (day.isoformat(),))

    def groups(self, mode):
        """Ordered {label: [(date, text), ...]}, newest first."""
        result = {}
        for iso, text in self.db.execute("SELECT day, text FROM pages ORDER BY day DESC"):
            d = date.fromisoformat(iso)
            result.setdefault(label(d, mode), []).append((d, text))
        return result


def label(d, mode):
    if mode == "Weeks":
        thursday = d + timedelta(days=3 - d.weekday())
        return f"Week {d.isocalendar()[1]} - {thursday:%b %Y}"
    if mode == "Months":
        return f"{d:%B %Y}"
    if mode == "Years":
        return str(d.year)
    return ""
