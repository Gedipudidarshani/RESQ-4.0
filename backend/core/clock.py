"""UTC clock returning a NAIVE UTC datetime, so stored ISO strings keep their original format
without using the deprecated naive-now call."""
from datetime import datetime, timezone


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)
