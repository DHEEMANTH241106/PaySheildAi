from typing import Dict, List
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)

from backend.services.communication.message_classifier import MessageClassifier

# Independently authored evaluation messages (NOT derived from generate_dataset.py templates)
INDEPENDENT_EVAL_SET: List[Dict[str, str]] = [
    # SAFE (10 messages, including tricky legitimate bank/promo messages)
    {"message": "Bro I GPayed you 350 for the movie tickets, check once.", "category": "SAFE"},
    {"message": "Your HDFC Bank A/c XX4821 is credited with INR 12,500.00 on 15-Dec.", "category": "SAFE"},
    {"message": "Reminder: BESCOM electricity bill of Rs 1,420 is due on 20 Dec.", "category": "SAFE"},
    {"message": "Get 10% instant cashback up to Rs 75 when you pay via UPI inside the Swiggy app.", "category": "SAFE"},
    {"message": "Please transfer 800 to ananya.k@okicici for the birthday cake split.", "category": "SAFE"},
    {"message": "Your Amazon order has been shipped and will arrive by Thursday.", "category": "SAFE"},
    {"message": "Dear user, your monthly Jio fiber invoice of Rs 999 is ready in the MyJio app.", "category": "SAFE"},
    {"message": "Paid Rs 240 at Metro Supermarket using BHIM UPI.", "category": "SAFE"},
    {"message": "Can we meet at 6 PM near Indiranagar metro station?", "category": "SAFE"},
    {"message": "Flat 5% cashback on metro card recharge on the official Paytm app this week.", "category": "SAFE"},

    # FAKE_CASHBACK (5 messages)
    {"message": "Woohoo! Scratch card unlocked Rs 4,999 cashback. Pay Rs 49 fee at https://gpay-bonus-claim.xyz to withdraw.", "category": "FAKE_CASHBACK"},
    {"message": "You got a special Diwali UPI cashback of 7,500! Send Rs 99 to claim.reward@ybl to activate.", "category": "FAKE_CASHBACK"},
    {"message": "PhonePe bonus alert: Rs 2,500 cashback is waiting. Pay Rs 50 verification charge to bonus99@upi.", "category": "FAKE_CASHBACK"},
    {"message": "Claim your Rs 1,999 cashback voucher now by paying Rs 29 handling fee at www.cashback-unlock.top", "category": "FAKE_CASHBACK"},
    {"message": "Congratulations user! Rs 8,000 cashback approved, transfer Rs 150 GST to release@okaxis.", "category": "FAKE_CASHBACK"},

    # LOTTERY_PRIZE_SCAM (5 messages)
    {"message": "Your mobile number was picked in the Mega Bumper Draw for Rs 25,000! Deposit Rs 500 to draw@upi.", "category": "LOTTERY_PRIZE_SCAM"},
    {"message": "KBC Season Winner: You won Rs 15,000 cash prize. Pay Rs 250 registration fee at https://kbc-prize-desk.xyz", "category": "LOTTERY_PRIZE_SCAM"},
    {"message": "Lucky winner! Transfer Rs 300 processing charge to winbox@ybl to receive your Rs 10,000 prize.", "category": "LOTTERY_PRIZE_SCAM"},
    {"message": "You have won a brand new iPhone and Rs 5,000! Click bit.ly/claim-prize-now and pay Rs 199 courier fee.", "category": "LOTTERY_PRIZE_SCAM"},
    {"message": "National UPI Sweepstakes: Rs 50,000 prize awaits. Send Rs 1,000 tax to claimfunds@ibl.", "category": "LOTTERY_PRIZE_SCAM"},

    # FAKE_BANK_KYC (5 messages)
    {"message": "Alert: Your SBI savings account will be frozen in 12 hours. Complete e-KYC at http://sbi-kyc-portal.xyz", "category": "FAKE_BANK_KYC"},
    {"message": "HDFC Notice: Your PAN is unlinked. Update KYC immediately via https://hdfc-pan-verify.top or card stops.", "category": "FAKE_BANK_KYC"},
    {"message": "Your Axis Bank netbanking is suspended due to expired KYC. Verify now at www.axis-kyc-alert.club", "category": "FAKE_BANK_KYC"},
    {"message": "ICICI Compliance: Re-verify your bank KYC today at http://192.168.10.22/kyc to avoid permanent block.", "category": "FAKE_BANK_KYC"},
    {"message": "RBI Warning: Your UPI ID will be deactivated tonight unless KYC is updated at https://rbi-kyc-check.xyz", "category": "FAKE_BANK_KYC"},

    # IMPERSONATION (5 messages)
    {"message": "This is Rajesh from SBI fraud department. Move Rs 5,000 to safe account safeguard@upi immediately.", "category": "IMPERSONATION"},
    {"message": "HDFC security officer speaking: Your account is hacked, pay Rs 500 to verifydesk@ybl to block attacker.", "category": "IMPERSONATION"},
    {"message": "NPCI compliance officer here. Approve Rs 199 mandate to npci.help@paytm to stop auto-debit.", "category": "IMPERSONATION"},
    {"message": "Bank manager calling: Urgent verification required at https://sbi-officer-desk.xyz to keep account active.", "category": "IMPERSONATION"},
    {"message": "Official RBI vigilance team: Transfer Rs 1,000 verification deposit to rbi.audit@upi.", "category": "IMPERSONATION"},

    # OTP_PIN_REQUEST (5 messages)
    {"message": "Please tell me the 6-digit OTP you just received so I can process your Rs 2,000 refund.", "category": "OTP_PIN_REQUEST"},
    {"message": "To credit Rs 3,500 cashback into your bank, enter your 4-digit UPI PIN on https://pin-credit.xyz", "category": "OTP_PIN_REQUEST"},
    {"message": "Reply with your SMS OTP and MPIN to complete merchant reversal of Rs 1,200.", "category": "OTP_PIN_REQUEST"},
    {"message": "Accept the Rs 5,000 collect notification and type your UPI PIN to receive the money.", "category": "OTP_PIN_REQUEST"},
    {"message": "Share OTP immediately with our agent to unlock your pending Rs 900 refund.", "category": "OTP_PIN_REQUEST"},

    # URGENCY_SOCIAL_ENGINEERING (5 messages)
    {"message": "Emergency! Mom is in ICU, please send Rs 15,000 right now to urgent.med@okaxis, will return tonight.", "category": "URGENCY_SOCIAL_ENGINEERING"},
    {"message": "Hey, I am stuck at the airport and lost my wallet. Transfer Rs 4,000 urgently to helpnow@ybl.", "category": "URGENCY_SOCIAL_ENGINEERING"},
    {"message": "Cyber cell notice: Pay Rs 3,000 penalty within 1 hour to legal.cell@upi to avoid arrest warrant.", "category": "URGENCY_SOCIAL_ENGINEERING"},
    {"message": "Power supply disconnection scheduled tonight! Pay Rs 2,500 immediately to powerbill@ibl.", "category": "URGENCY_SOCIAL_ENGINEERING"},
    {"message": "This is your director, stuck in a client call. Send Rs 10,000 to vendor.pay@upi right away.", "category": "URGENCY_SOCIAL_ENGINEERING"},

    # FAKE_CUSTOMER_CARE (5 messages)
    {"message": "Paytm refund helpline: Install AnyDesk and share code with our executive for your Rs 1,500 refund.", "category": "FAKE_CUSTOMER_CARE"},
    {"message": "Flipkart support desk: Your Rs 2,200 order refund is stuck. Pay Rs 99 to support.refund@upi to release.", "category": "FAKE_CUSTOMER_CARE"},
    {"message": "PhonePe customer care: Reverse your failed Rs 3,000 payment at https://phonepe-care-help.xyz", "category": "FAKE_CUSTOMER_CARE"},
    {"message": "Amazon helpline: Click www.amazon-refund-ticket.top to claim your pending Rs 850 return.", "category": "FAKE_CUSTOMER_CARE"},
    {"message": "UPI Toll-Free Support: Download TeamViewer quick support to receive your Rs 4,000 failed transfer.", "category": "FAKE_CUSTOMER_CARE"},
]


def evaluate_independent_set():
    classifier = MessageClassifier()
    if not classifier.model_loaded:
        raise RuntimeError("Trained communication model artifacts not found.")

    y_true = [item["category"] for item in INDEPENDENT_EVAL_SET]
    y_pred = []
    results = []

    for item in INDEPENDENT_EVAL_SET:
        pred = classifier.predict(item["message"])
        y_pred.append(pred["predicted_category"])
        results.append(
            {
                "message": item["message"],
                "true": item["category"],
                "pred": pred["predicted_category"],
                "suspicious_prob": pred["suspicious_probability"],
            }
        )

    labels = sorted(list(set(y_true) | set(y_pred)))
    acc = accuracy_score(y_true, y_pred)
    macro_f1 = f1_score(y_true, y_pred, average="macro", zero_division=0)
    weighted_f1 = f1_score(y_true, y_pred, average="weighted", zero_division=0)

    print("=" * 72)
    print("INDEPENDENT OUT-OF-TEMPLATE EVALUATION (45 UNSEEN MESSAGES)")
    print("=" * 72)
    print(f"Accuracy:    {acc:.4f}")
    print(f"Macro F1:    {macro_f1:.4f}")
    print(f"Weighted F1: {weighted_f1:.4f}\n")
    print("Classification Report (Per-Class Precision & Recall):")
    print(classification_report(y_true, y_pred, labels=labels, zero_division=0))
    print("Confusion Matrix (rows=true, cols=pred):")
    print(f"Labels order: {labels}")
    print(confusion_matrix(y_true, y_pred, labels=labels))

    false_positives = [r for r in results if r["true"] == "SAFE" and r["pred"] != "SAFE"]
    errors = [r for r in results if r["true"] != r["pred"]]

    print(f"\nFalse Positives (SAFE predicted as suspicious): {len(false_positives)}")
    for fp in false_positives:
        print(f"  - Pred={fp['pred']} (susp_prob={fp['suspicious_prob']}): {fp['message']}")

    print(f"\nAll Misclassified Examples: {len(errors)} / {len(results)}")
    for err in errors:
        print(
            f"  - True={err['true']} | Pred={err['pred']} "
            f"(susp_prob={err['suspicious_prob']}): {err['message']}"
        )


if __name__ == "__main__":
    evaluate_independent_set()
