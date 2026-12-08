"""Run every test against a throw-away SQLite file, never the developer's resq_continuity.db."""
import os
import sys
import tempfile

_TMP = tempfile.mkdtemp(prefix="resq-test-")
os.environ["RESQ_DB_PATH"] = os.path.join(_TMP, "test.db")
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
