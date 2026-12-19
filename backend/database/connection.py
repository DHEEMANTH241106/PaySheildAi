from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = "sqlite:///./payshield.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


def initialize_database(database_engine=engine):
    inspector = inspect(database_engine)
    table_names = inspector.get_table_names()
    if "users" in table_names:
        user_columns = {
            column["name"]
            for column in inspector.get_columns("users")
        }
        with database_engine.begin() as connection:
            if "upi_id" not in user_columns:
                connection.execute(
                    text(
                        "ALTER TABLE users "
                        "ADD COLUMN upi_id VARCHAR(150)"
                    )
                )
    if "merchant_qr_payment_sessions" in table_names:
        qr_columns = {
            column["name"]
            for column in inspector.get_columns("merchant_qr_payment_sessions")
        }
        with database_engine.begin() as connection:
            if "confirmation_method" not in qr_columns:
                connection.execute(
                    text(
                        "ALTER TABLE merchant_qr_payment_sessions "
                        "ADD COLUMN confirmation_method VARCHAR(32)"
                    )
                )
            if "notification_evidence_status" not in qr_columns:
                connection.execute(
                    text(
                        "ALTER TABLE merchant_qr_payment_sessions "
                        "ADD COLUMN notification_evidence_status VARCHAR(40)"
                    )
                )
            if "expiry_reason" not in qr_columns:
                connection.execute(
                    text(
                        "ALTER TABLE merchant_qr_payment_sessions "
                        "ADD COLUMN expiry_reason VARCHAR(40)"
                    )
                )
    if "communication_flags" in table_names:
        existing_columns = {
            column["name"]
            for column in inspector.get_columns("communication_flags")
        }
        with database_engine.begin() as connection:
            if "analysis_id" not in existing_columns:
                connection.execute(
                    text(
                        "ALTER TABLE communication_flags "
                        "ADD COLUMN analysis_id VARCHAR(64)"
                    )
                )
            if "indicator_key" not in existing_columns:
                connection.execute(
                    text(
                        "ALTER TABLE communication_flags "
                        "ADD COLUMN indicator_key VARCHAR(64)"
                    )
                )
    Base.metadata.create_all(bind=database_engine)
    from database.tables import CommunicationFlag

    unique_indicator_index = next(
        index
        for index in CommunicationFlag.__table__.indexes
        if index.name == "uq_communication_flags_analysis_indicator"
    )
    unique_indicator_index.create(bind=database_engine, checkfirst=True)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()