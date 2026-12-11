import sqlite3
from typing import Optional, Dict

class TransactionRepository:
    def __init__(self, db_path: str = "payshield.db"):
        self.db_path = db_path
        self._initialize_db()

    def _initialize_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS transactions (
                    transaction_id TEXT PRIMARY KEY,
                    sender_id TEXT,
                    receiver_upi_id TEXT,
                    amount REAL,
                    timestamp TEXT,
                    is_synthetic BOOLEAN
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS assessments (
                    assessment_id TEXT PRIMARY KEY,
                    transaction_id TEXT,
                    risk_score INTEGER,
                    risk_level TEXT,
                    FOREIGN KEY(transaction_id) REFERENCES transactions(transaction_id)
                )
            """)

    def save_transaction(self, tx_data: Dict):
        # Implementation to save transaction
        pass

    def get_sender_history(self, sender_id: str):
        # Implementation to fetch historical transactions for profiling
        return []

repository = TransactionRepository()
