"""Generate labelled synthetic payment screenshots with leak-free train/validation/test splits."""
import argparse
import csv
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

BACKEND_DIR = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_DIR = BACKEND_DIR / "datasets" / "screenshot_training"
SYNTHETIC_DISCLAIMER = "SYNTHETIC TRAINING DATA - NOT A REAL PAYMENT"


def _load_font(size: int = 28):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _render_screenshot(
    dest: Path,
    amount: str | None,
    receiver: str | None,
    reference: str | None,
    status_text: str | None = "SUCCESS",
    timestamp_text: str = "19 Dec 2026, 10:00 AM",
    blur_radius: float = 0.0,
    patch_overlay: bool = False,
    low_res: bool = False,
    add_editor_meta: bool = False,
) -> None:
    image = Image.new("RGB", (1100, 780), "white")
    draw = ImageDraw.Draw(image)
    font = _load_font(28)

    draw.text((60, 45), "PAYSHIELD SYNTHETIC RECEIPT", font=font, fill="black")
    draw.text((60, 95), SYNTHETIC_DISCLAIMER, font=font, fill="red")
    if status_text is not None:
        draw.text((60, 185), f"Payment status {status_text}", font=font, fill="black")
    if amount is not None:
        draw.text((60, 265), f"Amount INR {amount}", font=font, fill="black")
    if receiver is not None:
        draw.text((60, 345), f"Receiver {receiver}", font=font, fill="black")
    if reference is not None:
        draw.text((60, 425), f"Transaction ID {reference}", font=font, fill="black")
    draw.text((60, 505), f"Date and time {timestamp_text}", font=font, fill="black")

    if patch_overlay:
        # Draw a distinct rectangular overlay patch around the amount region
        draw.rectangle([50, 250, 520, 315], fill="#F2F4F8", outline="#B0B8C4", width=3)
        draw.text((60, 265), f"Amount INR {amount or '999.00'}", font=font, fill="black")

    if blur_radius > 0:
        image = image.filter(ImageFilter.GaussianBlur(radius=blur_radius))

    if low_res:
        image = image.resize((260, 190), Image.Resampling.BILINEAR)

    dest.parent.mkdir(parents=True, exist_ok=True)
    if add_editor_meta:
        from PIL.PngImagePlugin import PngInfo
        meta = PngInfo()
        meta.add_text("Software", "Adobe Photoshop CC")
        image.save(dest, format="PNG", pnginfo=meta)
    else:
        image.save(dest, format="PNG")


def generate_training_dataset(output_dir: Path = DEFAULT_OUTPUT_DIR, seed: int = 20261219) -> list[dict]:
    rng = random.Random(seed)
    splits = [
        ("train", 30),       # 30 per class = 90
        ("validation", 10), # 10 per class = 30
        ("test", 15),       # 15 per class = 45
    ]
    rows: list[dict] = []

    for split_name, per_class in splits:
        split_prefix = split_name.upper()[:3]
        for idx in range(per_class):
            base_amt = round(rng.uniform(50.0, 4500.0), 2)
            base_amt_str = f"{base_amt:.2f}"
            merchant_upi = f"merchant-{split_prefix.lower()}-{idx}@upi"
            ref = f"{split_prefix}2026{idx:06d}"

            # 1. LOW risk: genuine consistent receipt
            fname_low = f"{split_name}/low_{idx:03d}.png"
            _render_screenshot(
                output_dir / fname_low,
                amount=base_amt_str,
                receiver=merchant_upi,
                reference=ref,
                status_text="SUCCESS",
            )
            rows.append({
                "filename": fname_low,
                "split": split_name,
                "risk_category": "LOW",
                "scenario": "genuine_consistent",
                "screenshot_amount": base_amt_str,
                "screenshot_receiver": merchant_upi,
                "screenshot_reference": ref,
                "trusted_exists": "true",
                "trusted_amount": base_amt_str,
                "trusted_receiver": merchant_upi,
                "trusted_reference": ref,
                "trusted_status": "SUCCESS",
            })

            # 2. MEDIUM risk: incomplete / missing ref / blurry / unmatched / pending
            med_variant = idx % 4
            fname_med = f"{split_name}/medium_{idx:03d}.png"
            med_ref = f"{split_prefix}MED{idx:06d}"
            if med_variant == 0:
                # Missing reference
                _render_screenshot(
                    output_dir / fname_med,
                    amount=base_amt_str,
                    receiver=merchant_upi,
                    reference=None,
                    status_text="SUCCESS",
                )
                med_scenario, trusted_exists, t_status = "missing_reference", "false", ""
            elif med_variant == 1:
                # Blurry / low quality
                _render_screenshot(
                    output_dir / fname_med,
                    amount=base_amt_str,
                    receiver=merchant_upi,
                    reference=med_ref,
                    status_text="SUCCESS",
                    blur_radius=3.5,
                    low_res=True,
                )
                med_scenario, trusted_exists, t_status = "blurry_low_quality", "true", "SUCCESS"
            elif med_variant == 2:
                # Unmatched reference (not in trusted records)
                _render_screenshot(
                    output_dir / fname_med,
                    amount=base_amt_str,
                    receiver=merchant_upi,
                    reference=f"{split_prefix}UNK{idx:06d}",
                    status_text="SUCCESS",
                )
                med_scenario, trusted_exists, t_status = "unmatched_reference", "false", ""
            else:
                # Pending payment
                _render_screenshot(
                    output_dir / fname_med,
                    amount=base_amt_str,
                    receiver=merchant_upi,
                    reference=med_ref,
                    status_text="PENDING",
                )
                med_scenario, trusted_exists, t_status = "pending_payment", "true", "PENDING"

            rows.append({
                "filename": fname_med,
                "split": split_name,
                "risk_category": "MEDIUM",
                "scenario": med_scenario,
                "screenshot_amount": base_amt_str,
                "screenshot_receiver": merchant_upi,
                "screenshot_reference": med_ref,
                "trusted_exists": trusted_exists,
                "trusted_amount": base_amt_str if trusted_exists == "true" else "",
                "trusted_receiver": merchant_upi if trusted_exists == "true" else "",
                "trusted_reference": med_ref if trusted_exists == "true" else "",
                "trusted_status": t_status,
            })

            # 3. HIGH risk: manipulated amount / receiver / failed / visual patch
            high_variant = idx % 4
            fname_high = f"{split_name}/high_{idx:03d}.png"
            high_ref = f"{split_prefix}HGH{idx:06d}"
            fake_amt = f"{base_amt + 250.0:.2f}"
            fake_upi = f"attacker-{split_prefix.lower()}-{idx}@upi"
            if high_variant == 0:
                _render_screenshot(
                    output_dir / fname_high,
                    amount=fake_amt,
                    receiver=merchant_upi,
                    reference=high_ref,
                    status_text="SUCCESS",
                )
                h_scenario, h_tstatus = "amount_manipulated", "SUCCESS"
            elif high_variant == 1:
                _render_screenshot(
                    output_dir / fname_high,
                    amount=base_amt_str,
                    receiver=fake_upi,
                    reference=high_ref,
                    status_text="SUCCESS",
                )
                h_scenario, h_tstatus = "receiver_manipulated", "SUCCESS"
            elif high_variant == 2:
                _render_screenshot(
                    output_dir / fname_high,
                    amount=base_amt_str,
                    receiver=merchant_upi,
                    reference=high_ref,
                    status_text="SUCCESS",
                )
                h_scenario, h_tstatus = "failed_record_spoofed", "FAILED"
            else:
                _render_screenshot(
                    output_dir / fname_high,
                    amount=fake_amt,
                    receiver=merchant_upi,
                    reference=high_ref,
                    status_text="SUCCESS",
                    patch_overlay=True,
                    add_editor_meta=True,
                )
                h_scenario, h_tstatus = "visually_tampered_overlay", "SUCCESS"

            rows.append({
                "filename": fname_high,
                "split": split_name,
                "risk_category": "HIGH",
                "scenario": h_scenario,
                "screenshot_amount": fake_amt if high_variant in (0, 3) else base_amt_str,
                "screenshot_receiver": fake_upi if high_variant == 1 else merchant_upi,
                "screenshot_reference": high_ref,
                "trusted_exists": "true",
                "trusted_amount": base_amt_str,
                "trusted_receiver": merchant_upi,
                "trusted_reference": high_ref,
                "trusted_status": h_tstatus,
            })

    output_dir.mkdir(parents=True, exist_ok=True)
    with (output_dir / "manifest.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--seed", type=int, default=20261219)
    args = parser.parse_args()
    rows = generate_training_dataset(args.output_dir, args.seed)
    print(f"Generated {len(rows)} synthetic screenshot samples in {args.output_dir}")


if __name__ == "__main__":
    main()
