"""Generate labelled synthetic receipt images; none represent real payments."""
import argparse
import csv
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


BACKEND_DIR = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_DIR = BACKEND_DIR / "datasets" / "synthetic_screenshots"
SYNTHETIC_DISCLAIMER = "SYNTHETIC DEMO DATA - NOT A REAL PAYMENT"


def _load_receipt_font(size: int = 28):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _draw_receipt(
    destination: Path,
    amount: str,
    receiver_upi_id: str,
    transaction_reference: str,
    payment_status: str = "SUCCESS",
) -> None:
    image = Image.new("RGB", (1200, 850), "white")
    draw = ImageDraw.Draw(image)
    regular_font = _load_receipt_font(28)

    draw.text((70, 55), "PAYSHIELD SYNTHETIC RECEIPT", font=regular_font, fill="black")
    draw.text((70, 105), SYNTHETIC_DISCLAIMER, font=regular_font, fill="red")
    draw.text((70, 210), f"Payment status {payment_status}", font=regular_font, fill="black")
    draw.text((70, 300), f"Amount INR {amount}", font=regular_font, fill="black")
    draw.text((70, 390), f"Receiver {receiver_upi_id}", font=regular_font, fill="black")
    draw.text((70, 480), f"Transaction ID {transaction_reference}", font=regular_font, fill="black")
    draw.text((70, 570), "Date and time 19 Dec 2026, 10:00 AM", font=regular_font, fill="black")
    image.save(destination, format="PNG")


def generate_dataset(output_dir: Path = DEFAULT_OUTPUT_DIR) -> list[dict[str, str]]:
    output_dir.mkdir(parents=True, exist_ok=True)
    genuine_amount = "100.00"
    genuine_receiver = "demo-merchant@upi"
    genuine_reference = "DEMO202612190001"
    scenarios = [
        ("synthetic_consistent_demo", genuine_amount, genuine_receiver, genuine_reference,
         "SUCCESS", "synthetic_consistent_with_trusted_demo_record"),
        ("amount_manipulated", "120.00", genuine_receiver, genuine_reference,
         "SUCCESS", "synthetic_amount_mismatch"),
        ("receiver_manipulated", genuine_amount, "changed-receiver@upi", genuine_reference,
         "SUCCESS", "synthetic_receiver_mismatch"),
        ("reference_manipulated", genuine_amount, genuine_receiver, "DEMO202612190999",
         "SUCCESS", "synthetic_reference_mismatch"),
        ("fake_reference", genuine_amount, genuine_receiver, "DEMO202612190555",
         "SUCCESS", "synthetic_no_trusted_record"),
        ("failed_payment", genuine_amount, genuine_receiver, "DEMO202612190777",
         "FAILED", "synthetic_failed_payment"),
        ("duplicate_reference", genuine_amount, genuine_receiver, genuine_reference,
         "SUCCESS", "synthetic_reused_transaction_reference"),
    ]
    manifest = []
    for scenario, amount, receiver, reference, payment_status, label in scenarios:
        filename = f"{scenario}.png"
        _draw_receipt(
            output_dir / filename,
            amount,
            receiver,
            reference,
            payment_status=payment_status,
        )
        manifest.append(
            {
                "filename": filename,
                "scenario": scenario,
                "label": label,
                "amount": amount,
                "receiver_upi_id": receiver,
                "transaction_reference": reference,
                "synthetic": "true",
                "disclaimer": SYNTHETIC_DISCLAIMER,
            }
        )

    with (output_dir / "manifest.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=manifest[0].keys())
        writer.writeheader()
        writer.writerows(manifest)

    # Also generate a standalone visually-tampered high-risk screenshot for direct testing
    _generate_tampered_high_risk(output_dir / "tampered_high_risk.png")
    return manifest


def _generate_tampered_high_risk(destination: Path) -> None:
    from PIL.PngImagePlugin import PngInfo
    image = Image.new("RGB", (1200, 850), "white")
    draw = ImageDraw.Draw(image)
    regular_font = _load_receipt_font(28)

    draw.text((70, 55), "PAYSHIELD SYNTHETIC RECEIPT", font=regular_font, fill="black")
    draw.text((70, 105), SYNTHETIC_DISCLAIMER, font=regular_font, fill="red")
    draw.text((70, 210), "Payment status SUCCESS", font=regular_font, fill="black")
    # Draw a visible rectangular patch overlay around the altered amount
    draw.rectangle([55, 285, 520, 345], fill="#F2F4F8", outline="#9AA5B1", width=3)
    draw.text((70, 300), "Amount INR 9500.00", font=regular_font, fill="black")
    draw.text((70, 390), "Receiver attacker-tampered@upi", font=regular_font, fill="black")
    draw.text((70, 480), "Transaction ID DEMO202612199999", font=regular_font, fill="black")
    draw.text((70, 570), "Date and time 19 Dec 2026, 10:00 AM", font=regular_font, fill="black")

    meta = PngInfo()
    meta.add_text("Software", "Adobe Photoshop CC")
    image.save(destination, format="PNG", pnginfo=meta)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()
    samples = generate_dataset(args.output_dir)
    print(f"Generated {len(samples)} synthetic screenshots under {args.output_dir}")
    print("All samples are labelled synthetic and are not evidence of real payments.")


if __name__ == "__main__":
    main()
