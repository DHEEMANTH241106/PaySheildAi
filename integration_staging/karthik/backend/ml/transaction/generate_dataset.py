import pandas as pd
import numpy as np
import os
import random

def generate_synthetic_transactions(num_records=1000, output_path="datasets/transaction/synthetic_transactions.csv"):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    np.random.seed(42)
    random.seed(42)

    data = []
    for i in range(num_records):
        tx_id = f"TXN{i+1000:06d}"
        sender_id = f"USER{random.randint(1, 100):03d}"
        receiver_id = f"receiver{random.randint(1, 50):03d}@demo"
        amount = round(float(np.random.exponential(scale=1000) + 10), 2)
        avg_amount = float(np.random.uniform(200, 2000))
        amount_dev = amount / avg_amount
        velocity = int(np.random.poisson(lam=1))
        new_beneficiary = random.choice([0, 1])
        receiver_reports = int(np.random.poisson(lam=0.2))
        communication_flag = random.choice([0, 0, 0, 0, 1])

        # Ground truth label generation (combining indicators)
        is_fraud = 0
        risk_score = 0
        if amount_dev > 5:
            risk_score += 3
        if receiver_reports > 0:
            risk_score += 4
        if communication_flag == 1:
            risk_score += 3
        if velocity > 3:
            risk_score += 2

        if risk_score >= 5 or (receiver_reports > 1 and communication_flag == 1):
            is_fraud = 1

        data.append({
            'transaction_id': tx_id,
            'sender_id': sender_id,
            'receiver_upi_id': receiver_id,
            'amount': amount,
            'avg_amount': avg_amount,
            'amount_deviation_ratio': amount_dev,
            'sender_velocity': velocity,
            'new_beneficiary': new_beneficiary,
            'receiver_report_count': receiver_reports,
            'communication_flag': communication_flag,
            'is_fraud': is_fraud
        })

    df = pd.DataFrame(data)
    df.to_csv(output_path, index=False)
    print(f"Dataset generated at {output_path} with {len(df)} records. Fraud ratio: {df['is_fraud'].mean():.2%}")
    return df

if __name__ == "__main__":
    generate_synthetic_transactions()
