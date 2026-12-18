from contextlib import contextmanager
import sqlite3
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "database" / "payment_records.db"

SAMPLE_TRUSTED_RECORDS = [
    (
        "T2612121447356596253401",
        "451282223438",
        50.0,
        "TEJASAIMANI@ybl",
        "02:47 PM on 12 Dec 2026",
        "SUCCESS",
    ),
    (
        "T2612121724122341717293",
        "297865991846",
        30.0,
        "243019285364698@cnrb",
        "05:24 PM on 12 Dec 2026",
        "SUCCESS",
    ),
    (
        "T2611211238297462135741",
        "311619944837",
        50.0,
        "XXXXXX0446@naviaxis",
        "12:38 PM on 21 Nov 2026",
        "SUCCESS",
    ),
    (
        "T2612150900000000000001",
        "999888777666",
        100.0,
        "merchant@ybl",
        "09:00 AM on 15 Dec 2026",
        "PENDING",
    ),
]


@contextmanager
def get_connection(db_path: Optional[Path] = None) -> Iterator[sqlite3.Connection]:
    """Open and reliably close a SQLite connection to the PayShield database."""
    target = Path(db_path) if db_path else DEFAULT_DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target))
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db(db_path: Optional[Path] = None) -> None:
    """
    Ensure the payment_records schema exists without modifying or deleting existing records.
    """
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS payment_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_id TEXT UNIQUE NOT NULL,
                utr TEXT,
                amount REAL NOT NULL,
                receiver_upi_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                payment_status TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_payment_records_utr
            ON payment_records (utr)
            """
        )
        conn.commit()


def seed_sample_records(db_path: Optional[Path] = None) -> int:
    """
    Non-destructively seed sample trusted records only when payment_records is empty.
    Returns the number of inserted rows.
    """
    init_db(db_path)
    with get_connection(db_path) as conn:
        count_row = conn.execute("SELECT COUNT(*) AS cnt FROM payment_records").fetchone()
        if count_row and count_row["cnt"] > 0:
            return 0

        inserted = 0
        for record in SAMPLE_TRUSTED_RECORDS:
            cursor = conn.execute(
                """
                INSERT OR IGNORE INTO payment_records (
                    transaction_id, utr, amount, receiver_upi_id, timestamp, payment_status
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                record,
            )
            inserted += cursor.rowcount
        conn.commit()
        return inserted


def get_payment_record_by_reference(
    transaction_id: Optional[str] = None,
    utr: Optional[str] = None,
    db_path: Optional[Path] = None,
) -> Optional[Dict[str, Any]]:
    """
    Retrieve a single trusted payment record using parameterized SQL queries.
    Matches against transaction_id first, then falls back to utr.
    """
    init_db(db_path)
    clean_tx = transaction_id.strip() if transaction_id else None
    clean_utr = utr.strip() if utr else None

    if not clean_tx and not clean_utr:
        return None

    with get_connection(db_path) as conn:
        if clean_tx:
            row = conn.execute(
                """
                SELECT id, transaction_id, utr, amount, receiver_upi_id, timestamp, payment_status
                FROM payment_records
                WHERE LOWER(TRIM(transaction_id)) = LOWER(?)
                   OR LOWER(TRIM(utr)) = LOWER(?)
                LIMIT 1
                """,
                (clean_tx, clean_tx),
            ).fetchone()
            if row:
                return dict(row)

        if clean_utr:
            row = conn.execute(
                """
                SELECT id, transaction_id, utr, amount, receiver_upi_id, timestamp, payment_status
                FROM payment_records
                WHERE LOWER(TRIM(utr)) = LOWER(?)
                   OR LOWER(TRIM(transaction_id)) = LOWER(?)
                LIMIT 1
                """,
                (clean_utr, clean_utr),
            ).fetchone()
            if row:
                return dict(row)

    return None


def list_payment_records(
    limit: int = 100, db_path: Optional[Path] = None
) -> List[Dict[str, Any]]:
    """List trusted payment records using a parameterized LIMIT query."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, transaction_id, utr, amount, receiver_upi_id, timestamp, payment_status
            FROM payment_records
            ORDER BY id ASC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]
