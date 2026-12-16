import os
import random
import pandas as pd


def generate_communication_dataset(
    output_path: str = "backend/ml/communication/dataset/communication_dataset.csv",
    seed: int = 42,
) -> pd.DataFrame:
    """Generate a balanced synthetic dataset for UPI fraud communication detection."""
    random.seed(seed)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    templates = {
        "SAFE": [
            "Hi, I have sent you ₹{amt}. Please check your account.",
            "Your electricity bill payment of ₹{amt} is due tomorrow.",
            "Hey, transferred ₹{amt} for dinner last night via UPI.",
            "Reminder: Your mobile postpaid bill of ₹{amt} is due on 18th.",
            "Payment of ₹{amt} to {upi} was successful. Ref No {num}.",
            "Thank you for shopping with us! Your order #{num} is confirmed.",
            "Get 5% cashback up to ₹100 on your next grocery order above ₹500 in the official app. No coupon needed.",
            "Festive offer: Flat ₹50 cashback on utility bill payments made inside the merchant app this weekend.",
            "Hi Mom, reached home safely. Will call you in the evening.",
            "Can you send me ₹{amt} for the cab split? My UPI is {upi}.",
            "Your broadband invoice for ₹{amt} has been generated. Auto-pay is scheduled.",
            "Meeting rescheduled to 4 PM today. Please join on time.",
            "Your parcel has been delivered. Thank you for choosing our service.",
            "Enjoy 10% instant discount on movie tickets booked directly on the official portal.",
            "Rent of ₹{amt} paid for this month. Let me know once received.",
            "Your water bill of ₹{amt} is due next week.",
            "Happy Birthday! Wishing you a great year ahead.",
            "Salary of ₹{amt} has been credited to your account.",
        ],
        "FAKE_CASHBACK": [
            "Congratulations! You have won ₹{amt} cashback. Pay ₹{fee} processing fee to {upi}. Click {url} to claim.",
            "Congratulations! You won ₹{amt} cashback. Pay ₹{fee} to claim your reward.",
            "Exclusive UPI reward: ₹{amt} cashback waiting! Send ₹{fee} verification charge to {upi} now.",
            "You are selected for ₹{amt} Google Pay cashback! Open {url} and approve collect request.",
            "Claim your ₹{amt} PhonePe scratch card cashback today. Pay ₹{fee} GST fee to {upi}.",
            "Instant ₹{amt} cashback credited pending! Click {url} and pay ₹{fee} to unlock.",
            "Special cashback bonus of ₹{amt}! Transfer ₹{fee} to {upi} to activate reward.",
            "Hurray! You received a ₹{amt} cashback voucher. Visit {url} and pay ₹{fee} handling fee.",
        ],
        "LOTTERY_PRIZE_SCAM": [
            "Send ₹{fee} to {upi} to receive your prize of ₹{amt}.",
            "You won ₹{amt} in the National UPI Lucky Draw! Pay ₹{fee} registration fee to {upi}.",
            "Congratulations! Your mobile number won ₹{amt} lottery prize. Click {url} to claim.",
            "KBC Lucky Winner! You won ₹{amt}. Contact {upi} and pay ₹{fee} tax to release funds.",
            "Mega bumper prize of ₹{amt} awaits you! Deposit ₹{fee} processing charge at {url}.",
            "Winner Alert: Claim your ₹{amt} cash prize within 2 hours by paying ₹{fee} to {upi}.",
            "You have been chosen as today's lucky draw winner for ₹{amt}. Visit {url} to pay ₹{fee} fee.",
        ],
        "FAKE_BANK_KYC": [
            "Your bank account will be blocked today. Update your KYC immediately using this link {url}.",
            "Dear customer, your SBI KYC has expired. Account suspended in 24 hours. Verify at {url}.",
            "Alert: Your PAN card is not linked to your bank account. Update KYC now at {url} or account freezes.",
            "Urgent HDFC KYC notice: Complete e-KYC verification at {url} to avoid permanent account block.",
            "Your debit card and netbanking will be deactivated tonight. Update KYC details at {url}.",
            "RBI compliance alert: Re-verify your bank KYC immediately via {url} to prevent suspension.",
            "ICICI Bank warning: Your account is on hold due to pending KYC. Click {url} immediately.",
        ],
        "IMPERSONATION": [
            "Hello, I am calling from SBI bank verification desk. Send ₹{fee} to {upi} to reactivate your account.",
            "This is HDFC official security team. Your account is compromised; transfer funds to safe UPI {upi}.",
            "Official RBI fraud department notice: Verify your identity by paying ₹{fee} to {upi}.",
            "NPCI support officer here. Approve the ₹{fee} mandate to {upi} to stop unauthorized debit.",
            "Paytm merchant compliance team: Your wallet is flagged. Verify with ₹{fee} transfer to {upi}.",
            "Bank manager speaking: Urgent verification needed on {url} to keep your UPI active.",
        ],
        "OTP_PIN_REQUEST": [
            "Share your 6-digit OTP to complete the ₹{amt} refund to your bank account.",
            "Enter your UPI PIN on {url} to receive ₹{amt} cashback in your account.",
            "To verify your account and receive ₹{amt}, please reply with your OTP and UPI PIN.",
            "Customer verification: Provide the OTP sent to your phone and your 4-digit MPIN immediately.",
            "Approve the collect request and enter your UPI PIN to credit ₹{amt} into your bank.",
            "Do not miss your ₹{amt} refund. Share OTP {num} or enter UPI PIN at {url}.",
        ],
        "URGENCY_SOCIAL_ENGINEERING": [
            "Urgent! I am stuck in a medical emergency, please send ₹{amt} to {upi} immediately.",
            "Please transfer ₹{amt} right now to {upi}, my phone battery is dying and I need help.",
            "This is your manager, I am in a meeting. Send ₹{amt} urgently to {upi}, will reimburse today.",
            "Final warning: Legal action will be taken within 1 hour unless ₹{amt} is paid to {upi}.",
            "Your electricity will be disconnected tonight! Pay ₹{amt} immediately to {upi} to avoid cutoff.",
            "Police cyber cell notice: Pay ₹{amt} penalty to {upi} immediately to avoid arrest warrant.",
        ],
        "FAKE_CUSTOMER_CARE": [
            "Customer care helpline: Your refund of ₹{amt} is pending. Download support app at {url} or pay ₹{fee} to {upi}.",
            "UPI Helpline Desk: Call our support executive and share screen via AnyDesk to get ₹{amt} refund.",
            "Amazon refund support: Click {url} and pay ₹{fee} verification to process your ₹{amt} refund.",
            "PhonePe customer support: Your failed transaction of ₹{amt} can be reversed at {url}.",
            "Toll-free customer care update: Complete refund ticket at {url} by entering your UPI details.",
            "Flipkart support team: Pay ₹{fee} to {upi} to release your ₹{amt} stuck order refund.",
        ],
    }

    amounts = [100, 250, 500, 1000, 2000, 5000, 10000, 25000, 50000]
    fees = [10, 49, 99, 100, 199, 500, 1000, 2000]
    upis = [
        "reward123@upi",
        "claimbonus@okaxis",
        "kycverify@ybl",
        "supportdesk@paytm",
        "prizewinner@ibl",
        "urgenthelp@okicici",
        "refundcare@upi",
        "rahul.sharma@okhdfcbank",
        "merchant.store@ybl",
    ]
    urls = [
        "https://fake-cashback-example.com",
        "https://fake-bank-example.com",
        "http://sbi-kyc-update-alert.xyz/verify",
        "https://bit.ly/3xClaimNow",
        "http://192.168.1.50/kyc",
        "https://paytm-refund-support.top/claim",
        "www.hdfc-verify-account.club",
    ]

    rows = []
    # Generate ~80 samples per fraud class and ~240 SAFE samples for balanced learning
    for label, tmpl_list in templates.items():
        repeat_count = 14 if label == "SAFE" else 12
        for _ in range(repeat_count):
            for tmpl in tmpl_list:
                msg = tmpl.format(
                    amt=random.choice(amounts),
                    fee=random.choice(fees),
                    upi=random.choice(upis),
                    url=random.choice(urls),
                    num=random.randint(100000, 999999),
                )
                rows.append({"message": msg, "category": label, "is_suspicious": 0 if label == "SAFE" else 1})

    df = pd.DataFrame(rows).sample(frac=1.0, random_state=seed).reset_index(drop=True)
    df.to_csv(output_path, index=False)
    print(f"Generated {len(df)} records at {output_path}. Suspicious ratio: {df['is_suspicious'].mean():.2%}")
    return df


if __name__ == "__main__":
    generate_communication_dataset()
