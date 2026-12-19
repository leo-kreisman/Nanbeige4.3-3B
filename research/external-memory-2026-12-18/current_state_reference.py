"""Reference state ledger, not an installed OMP extension or an LLM evaluator."""
import json
import sqlite3

TERMINAL = {"completed", "cancelled", "superseded"}
ALLOWED = {
    None: {"pending"},
    "pending": {"pending", "in_progress", "blocked", "cancelled", "superseded"},
    "in_progress": {"in_progress", "blocked", "completed", "cancelled", "superseded"},
    "blocked": {"blocked", "in_progress", "cancelled", "superseded"},
    "completed": set(), "cancelled": set(), "superseded": set(),
}

class Ledger:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript('''
        CREATE TABLE IF NOT EXISTS events (
          seq INTEGER PRIMARY KEY, project TEXT NOT NULL, task TEXT NOT NULL,
          revision INTEGER NOT NULL, state TEXT NOT NULL, text TEXT NOT NULL,
          evidence TEXT NOT NULL, UNIQUE(project,task,revision));
        CREATE TABLE IF NOT EXISTS current (
          project TEXT NOT NULL, task TEXT NOT NULL, revision INTEGER NOT NULL,
          state TEXT NOT NULL, text TEXT NOT NULL, evidence TEXT NOT NULL,
          PRIMARY KEY(project,task));
        ''')

    def transition(self, project, task, expected_revision, state, text, evidence=""):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            row = self.db.execute("SELECT * FROM current WHERE project=? AND task=?", (project,task)).fetchone()
            old = row["state"] if row else None
            revision = row["revision"] if row else 0
            if revision != expected_revision:
                raise ValueError("Stale revision rejected")
            if state not in ALLOWED[old]:
                raise ValueError("Illegal transition; terminal tasks cannot silently reopen")
            if state == "completed" and not evidence:
                raise ValueError("Completion requires an evidence reference")
            new = revision + 1
            values = (project, task, new, state, text, evidence)
            self.db.execute("INSERT INTO events(project,task,revision,state,text,evidence) VALUES(?,?,?,?,?,?)", values)
            self.db.execute("INSERT OR REPLACE INTO current VALUES(?,?,?,?,?,?)", values)
            self.db.commit()
            return new
        except Exception:
            self.db.rollback()
            raise

    def active(self, project):
        return [dict(r) for r in self.db.execute(
            "SELECT * FROM current WHERE project=? AND state IN ('pending','in_progress','blocked') ORDER BY task", (project,))]

    def current_search(self, project, query):
        # Search latest materialized rows, never raw history as actionable tasks.
        return [r for r in self.active(project) if query.casefold() in (r["task"]+' '+r["text"]).casefold()]

    def snapshot(self, project, count_tokens, limit=1500):
        active = self.active(project)
        completed = [dict(r) for r in self.db.execute(
            "SELECT task,state,evidence FROM current WHERE project=? AND state='completed' ORDER BY task", (project,))]
        body = json.dumps({"project":project,"active":active,"recent_completions":completed[-5:]},ensure_ascii=False,sort_keys=True)
        if count_tokens(body)>limit:
            # Never truncate critical state silently; caller must split the task or
            # load a smaller explicit working set before rotating context.
            raise ValueError("Snapshot exceeds token budget; rotation must stop")
        return body
