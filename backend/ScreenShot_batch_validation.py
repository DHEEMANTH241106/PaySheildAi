import httpx
import io
import sys
from datetime import datetime, timezone
from PIL import Image, ImageDraw, ImageFont

BASE = "http://127.0.0.1:8000"
MERCHANT = "363a9a07-3faf-4fe1-be83-08d00035c869"
HEADERS = {"X-Merchant-ID": MERCHANT}
results = []

def check(name, passed, detail=""):
    results.append((name, passed, detail))
    print(f"[{'PASS' if passed else 'FAIL'}] {name} {detail}")

def make_receipt(transaction_id, status, timestamp):
    img = Image.new("RGB", (1200, 850), "white")
    draw = ImageDraw.Draw(img)
    font_path = r"C:\Windows\Fonts\arial.ttf"
    bold_path = r"C:\Windows\Fonts\arialbd.ttf"

    def font(size, bold=False):
        try:
            return ImageFont.truetype(bold_path if bold else font_path, size)
        except Exception:
            return ImageFont.load_default()

    draw.text((80, 65), "PAYMENT VERIFICATION TEST", font=font(34, True), fill="black")
    draw.text((80, 125), "SYNTHETIC DATA - NOT A REAL PAYMENT RECEIPT",
              font=font(22, True), fill="red")
    draw.text((100, 220), "Payment status", font=font(26), fill="black")
    draw.text((100, 270), status, font=font(46, True), fill="black")
    draw.text((100, 380), "Amount INR 100.00", font=font(29), fill="black")
    draw.text((100, 465), "Receiver UPI ID payshieldtest@upi",
              font=font(27), fill="black")
    draw.text((100, 550), f"Transaction ID {transaction_id}",
              font=font(27), fill="black")
    draw.text((100, 635), f"Date and time {timestamp}",
              font=font(27), fill="black")
    draw.text((100, 755), "For local testing only", font=font(20), fill="gray")

    output = io.BytesIO()
    img.save(output, format="PNG")
    return output.getvalue()

client = httpx.Client(timeout=60)

try:
    # 1. Backend health
    r = client.get(BASE + "/health")
    check("Backend health", r.status_code == 200, str(r.status_code))

    # 2. Merchant frontend
    r = client.get(BASE + "/merchant")
    check("Merchant dashboard page", r.status_code == 200, str(r.status_code))

    # 3. Create a separate test order
    r = client.post(
        BASE + "/api/v1/merchant/orders",
        headers=HEADERS,
        json={
            "product_name": "Automated Guna Failed Test",
            "description": "Batch validation",
            "amount_paise": 10000
        }
    )
    check("Create test order", r.status_code == 201, str(r.status_code))
    if r.status_code != 201:
        raise RuntimeError("Could not create test order: " + r.text)

    order_id = r.json()["order_id"]
    print("Test order:", order_id)

    # 4. Simulate FAILED payment
    reference = "GUNABATCHFAILED" + datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f")
    r = client.post(
        BASE + "/api/v1/demo/payments/simulate",
        headers=HEADERS,
        json={
            "order_id": order_id,
            "scenario": "FAILED",
            "transaction_reference": reference,
            "amount_paise": 10000
        }
    )
    simulation_ok = (
        r.status_code == 200
        and r.json().get("payment_status") == "FAILED"
    )
    check("Create FAILED payment record", simulation_ok, str(r.status_code))
    if not simulation_ok:
        raise RuntimeError("Failed payment simulation: " + r.text)

    # 5. Generate matching synthetic screenshot
    timestamp = datetime.now(timezone.utc).strftime("%d %b %Y, %I:%M %p")
    receipt = make_receipt(reference, "FAILED", timestamp)

    r = client.post(
        f"{BASE}/api/v1/merchant/orders/{order_id}/verify-screenshot",
        headers=HEADERS,
        files={"file": ("failed_test.png", receipt, "image/png")}
    )
    data = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
    failed_ok = (
        r.status_code == 200
        and data.get("verification_status") in ("FAILED", "MISMATCH", "FLAGGED_FOR_REVIEW")
        and data.get("trusted_payment_status") == "FAILED"
    )
    check("FAILED screenshot is not accepted as successful", failed_ok,
          str(data.get("verification_status", r.status_code)))

    # 6. Unsupported extension
    r = client.post(
        f"{BASE}/api/v1/merchant/orders/{order_id}/verify-screenshot",
        headers=HEADERS,
        files={"file": ("test.txt", b"not an image", "text/plain")}
    )
    check("Unsupported extension rejected", r.status_code == 400, str(r.status_code))

    # 7. Corrupted PNG with valid signature
    corrupted = b"\x89PNG\r\n\x1a\n" + b"invalid-image-data" * 10
    r = client.post(
        f"{BASE}/api/v1/merchant/orders/{order_id}/verify-screenshot",
        headers=HEADERS,
        files={"file": ("corrupted.png", corrupted, "image/png")}
    )
    check("Corrupted image rejected", r.status_code == 400, str(r.status_code))

    # 8. Oversized PNG
    oversized = b"\x89PNG\r\n\x1a\n" + b"0" * (5 * 1024 * 1024)
    r = client.post(
        f"{BASE}/api/v1/merchant/orders/{order_id}/verify-screenshot",
        headers=HEADERS,
        files={"file": ("oversized.png", oversized, "image/png")}
    )
    check("Oversized upload rejected", r.status_code == 400, str(r.status_code))

    # 9. Payment status endpoint remains available
    r = client.get(
        f"{BASE}/api/v1/merchant/orders/{order_id}/payment-status",
        headers=HEADERS
    )
    check("Payment status endpoint", r.status_code == 200, str(r.status_code))

except Exception as e:
    print("\nBATCH ERROR:", str(e))
    check("Batch execution", False, str(e))

finally:
    client.close()
    print("\n========== GUNA MODULE BATCH REPORT ==========")
    passed = sum(1 for _, ok, _ in results if ok)
    failed = len(results) - passed
    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'} | {name} | {detail}")
    print("----------------------------------------------")
    print(f"TOTAL: {len(results)} | PASSED: {passed} | FAILED: {failed}")
    print("==============================================")
    sys.exit(1 if failed else 0)


