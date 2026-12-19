"""Generate clearly synthetic UPI-like transaction records for model demos."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd


BACKEND_DIR = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = BACKEND_DIR / "datasets" / "synthetic_transaction_records.csv"
FEATURE_COLUMNS = [
    "amount",
    "amount_deviation_ratio",
    "sender_velocity",
    "new_beneficiary",
    "receiver_report_count",
    "validated_reports",
    "unverified_reports",
    "communication_flag",
    "amount_anomaly_flag",
    "high_amount_flag",
    "abnormal_frequency_flag",
    "suspicious_receiver_flag",
]


def generate_records(row_count: int = 10000, seed: int = 20261219) -> pd.DataFrame:
    if row_count < 100:
        raise ValueError("Generate at least 100 rows to create useful train/test splits.")

    rng = np.random.default_rng(seed)
    average_amount = np.clip(rng.lognormal(mean=5.1, sigma=1.0, size=row_count), 50, 50000)
    amount = np.clip(rng.lognormal(mean=5.5, sigma=1.15, size=row_count), 10, 500000)
    amount_deviation_ratio = np.clip(amount / average_amount, 0.05, 40)
    abnormal_frequency = rng.binomial(1, 0.035, size=row_count)
    sender_velocity = np.clip(rng.poisson(lam=1.8, size=row_count), 0, 10)
    sender_velocity = np.where(
        abnormal_frequency == 1,
        rng.integers(11, 21, size=row_count),
        sender_velocity,
    )
    new_beneficiary = rng.binomial(1, 0.36, size=row_count)
    validated_reports = rng.choice([0, 1, 2], size=row_count, p=[0.955, 0.04, 0.005])
    unverified_reports = rng.choice([0, 1, 2, 3], size=row_count, p=[0.78, 0.17, 0.04, 0.01])
    receiver_report_count = validated_reports

    communication_probability = np.where(validated_reports > 0, 0.95, 0.12)
    communication_flag = rng.binomial(1, communication_probability)
    amount_anomaly_flag = (amount_deviation_ratio >= 5).astype(int)
    high_amount_flag = (amount >= 15000).astype(int)
    abnormal_frequency_flag = (sender_velocity > 10).astype(int)
    suspicious_receiver_flag = (validated_reports > 0).astype(int)

    # Labels are sampled from a transparent synthetic risk process. Unverified
    # reports alone do not increase the generated fraud probability.
    transaction_type = rng.choice(["P2P", "P2M", "OTHER"], size=row_count, p=[0.62, 0.3, 0.08])
    # Include legitimate high-value and fraudulent low-value records so amount
    # alone is never a label. 30% of high-value rows are explicitly genuine.
    legitimate_high_value = (
        (amount >= 50000)
        & (validated_reports == 0)
        & (sender_velocity <= 5)
        & (rng.random(row_count) < 0.30)
    ).astype(int)
    log_odds = (
        -4.1
        + 3.2 * suspicious_receiver_flag
        + 1.8 * amount_anomaly_flag
        + 2.2 * abnormal_frequency_flag
        + 0.6 * new_beneficiary
        + 0.8 * (high_amount_flag & (amount_anomaly_flag == 1))
        - 2.5 * legitimate_high_value
        + 0.15 * (transaction_type == "P2P")
    )
    fraud_probability = 1 / (1 + np.exp(-log_odds))
    fraud_label = rng.binomial(1, fraud_probability)

    records = pd.DataFrame(
        {
            "sender_upi_id": [f"synthetic-sender-{index:06d}@demo" for index in range(row_count)],
            "receiver_upi_id": [f"synthetic-receiver-{index:06d}@demo" for index in range(row_count)],
            "amount": amount.round(2),
            "amount_deviation_ratio": amount_deviation_ratio.round(4),
            "sender_velocity": sender_velocity.astype(int),
            "new_beneficiary": new_beneficiary.astype(int),
            "receiver_report_count": receiver_report_count.astype(int),
            "validated_reports": validated_reports.astype(int),
            "unverified_reports": unverified_reports.astype(int),
            "communication_flag": communication_flag.astype(int),
            "amount_anomaly_flag": amount_anomaly_flag,
            "high_amount_flag": high_amount_flag,
            "abnormal_frequency_flag": abnormal_frequency_flag,
            "suspicious_receiver_flag": suspicious_receiver_flag,
            "transaction_type": transaction_type,
            "fraud_label": fraud_label.astype(int),
            "receiver_label": np.where(fraud_label == 1, "SYNTHETIC_FRAUD", "SYNTHETIC_GENUINE"),
            "data_source": "SYNTHETIC_DEMO_ONLY",
        }
    )
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, default=10000)
    parser.add_argument("--seed", type=int, default=20261219)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    records = generate_records(args.rows, args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    records.to_csv(args.output, index=False)
    print(f"Generated {len(records)} synthetic demo records: {args.output}")
    print(f"Fraud-labelled rows: {int(records['fraud_label'].sum())}")
    print("No real UPI IDs, transactions, or fraud reports are included.")


if __name__ == "__main__":
    main()
