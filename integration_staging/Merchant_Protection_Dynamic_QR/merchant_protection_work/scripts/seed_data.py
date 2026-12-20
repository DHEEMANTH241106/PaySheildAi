"""Create deterministic fictional demo data; repeat runs do not duplicate records."""
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.models import Merchant, MerchantOrder, PaymentRecord, PaymentVerification, utc_now  # noqa: E402
from app.services.payment_service import verify_payment  # noqa: E402


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        merchants = []
        for number in range(1, 4):
            user_id = f"demo-merchant-{number}"
            merchant = db.query(Merchant).filter_by(user_id=user_id).first()
            if not merchant:
                merchant = Merchant(
                    merchant_id=f"DEMO-M{number:03}",
                    user_id=user_id,
                    merchant_name=f"Demo Owner {number}",
                    shop_name=f"Demo Shop {number}",
                    email=f"merchant{number}@example.test",
                    phone_number=f"+91987654321{number}",
                    registered_upi_id=f"shop{number}@demo.upi",
                )
                db.add(merchant)
                db.flush()
            merchants.append(merchant)

        scenario_by_order = [
            "SUCCESS", "SUCCESS", "PENDING", "FAILED", "INCORRECT_AMOUNT",
            "INCORRECT_RECEIVER", "MISSING", "HIGH_RISK", "SUCCESS", "DUPLICATE",
            "PREVIOUSLY_USED",
        ]
        customers = [f"demo-customer-{n:02}" for n in range(1, 11)]
        for index in range(1, 26):
            merchant = merchants[(index - 1) % len(merchants)]
            order_id = f"DEMO-ORD-{index:04}"
            order = db.query(MerchantOrder).filter_by(order_id=order_id).first()
            if not order:
                order = MerchantOrder(
                    order_id=order_id,
                    merchant_id=merchant.merchant_id,
                    product_name=f"Demo item {index}",
                    description="Fictional seed-data order",
                    expected_amount_paise=50000 + index * 100,
                    currency="INR",
                    receiver_upi_id=merchant.registered_upi_id,
                    order_status="PENDING",
                    payment_reference=f"PS-SEED-{index:04}",
                    created_at=utc_now() - timedelta(days=index % 10),
                    expires_at=utc_now() + timedelta(days=1),
                )
                db.add(order)
                db.flush()

            scenario = scenario_by_order[(index - 1) % len(scenario_by_order)]
            reference = f"DEMO-TXN-SEED-{index:04}"
            if scenario in {"DUPLICATE", "PREVIOUSLY_USED"}:
                reference = "DEMO-TXN-SEED-0001"
            if scenario not in {"MISSING", "DUPLICATE", "PREVIOUSLY_USED"} and not db.query(PaymentRecord).filter_by(transaction_reference=reference).first():
                amount = order.expected_amount_paise
                receiver = merchant.registered_upi_id
                payment_status = scenario if scenario in {"SUCCESS", "PENDING", "FAILED"} else "SUCCESS"
                if scenario == "INCORRECT_AMOUNT":
                    amount = max(1, amount // 10)
                if scenario == "INCORRECT_RECEIVER":
                    receiver = "other-shop@demo.upi"
                db.add(PaymentRecord(
                    payment_id=f"DEMO-PAY-{index:04}",
                    transaction_reference=reference,
                    order_id=order.order_id,
                    merchant_id=merchant.merchant_id,
                    sender_id="demo-high-risk" if scenario == "HIGH_RISK" else customers[(index - 1) % len(customers)],
                    receiver_upi_id=receiver,
                    amount_paise=amount,
                    currency="INR",
                    payment_status=payment_status,
                    source="SIMULATED_PAYMENT_RECORD",
                    payment_timestamp=order.created_at + timedelta(minutes=5),
                ))
                db.flush()
            if scenario != "MISSING":
                verify_payment(db, merchant.merchant_id, order, reference)
            elif not db.query(PaymentVerification).filter_by(order_id=order.order_id, transaction_reference=reference).first():
                verify_payment(db, merchant.merchant_id, order, reference)
        db.commit()
        print("Seed data is ready: 3 demo merchants, 10 fictional customer IDs, and 25 orders.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
