"""Consistent read snapshots without committing a caller's transaction."""
from contextlib import contextmanager

@contextmanager
def read_snapshot(con):
    owns_transaction = not con.in_transaction
    if owns_transaction:
        con.execute("BEGIN")
    try:
        yield
    finally:
        if owns_transaction:
            con.rollback()
