import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np
from fastapi import HTTPException
from starlette.datastructures import UploadFile

from api.verification import upload_payment_screenshot, verify_payment
from main import app
from services.database_service import (
    get_payment_record_by_reference,
    init_db,
    list_payment_records,
    seed_sample_records,
)
from services.image_security_service import analyze_image_security
from services.ocr_service import extract_payment_data
from services.upload_service import (
    cleanup_temp_file,
    retain_evidence,
    validate_and_save_upload,
)
from services.verification_service import (
    verify_payment_against_db,
    verify_payment_screenshot,
)

BACKEND_DIR = Path(__file__).resolve().parent.parent
TEST_IMAGES_DIR = BACKEND_DIR / "test_images"


def _run_sync(coro):
    """Step an async coroutine synchronously without spawning an OS socketpair loop."""
    while True:
        try:
            coro.send(None)
        except StopIteration as stop:
            return stop.value


def _make_upload(filename: str, data: bytes) -> UploadFile:
    spooled = tempfile.SpooledTemporaryFile()
    spooled.write(data)
    spooled.seek(0)
    return UploadFile(filename=filename, file=spooled)


def _save_upload_sync(filename: str, data: bytes) -> Path:
    upload = _make_upload(filename, data)
    try:
        return _run_sync(validate_and_save_upload(upload))
    finally:
        _run_sync(upload.close())


def _render_receipt_png(
    amount: str,
    upi_id: str,
    tx_id: str,
    utr: str,
    timestamp: str,
    status_text: str,
) -> bytes:
    """Render a clean synthetic payment receipt PNG for OCR and end-to-end outcome testing."""
    canvas = np.full((900, 720, 3), 245, dtype=np.uint8)
    lines = [
        (status_text, 90, 1.0, 2),
        (timestamp, 145, 0.75, 2),
        ("Paid to", 230, 0.8, 2),
        (f"Merchant   Rs.{amount}", 290, 0.95, 2),
        (upi_id, 345, 0.85, 2),
        ("PhonePe Transaction ID", 450, 0.8, 2),
        (tx_id, 505, 0.85, 2),
        (f"UTR: {utr}", 590, 0.85, 2),
    ]
    for text, y, scale, thickness in lines:
        cv2.putText(
            canvas,
            text,
            (45, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            scale,
            (20, 20, 20),
            thickness,
            cv2.LINE_AA,
        )
    ok, encoded = cv2.imencode(".png", canvas)
    assert ok
    return encoded.tobytes()


class TestOCRService(unittest.TestCase):
    def test_sample_screenshots_extraction(self):
        expected = {
            "img2.jpeg": (50.0, "TEJASAIMANI@ybl", "T2612121447356596253401", "451282223438"),
            "img3.jpeg": (30.0, "243019285364698@cnrb", "T2612121724122341717293", "297865991846"),
            "payment.png": (50.0, "XXXXXX0446@naviaxis", "T2611211238297462135741", "311619944837"),
        }
        for fname, (amt, upi, tx, utr) in expected.items():
            res = extract_payment_data(str(TEST_IMAGES_DIR / fname))
            self.assertTrue(res["success"])
            fields = res["extracted_fields"]
            self.assertEqual(fields["amount"], amt)
            self.assertEqual(fields["receiver_upi_id"], upi)
            self.assertEqual(fields["transaction_id"], tx)
            self.assertEqual(fields["utr"], utr)
            self.assertEqual(fields["payment_status"], "SUCCESS")
            self.assertEqual(res["missing_fields"], [])

    def test_missing_and_unreadable_image(self):
        res = extract_payment_data(str(TEST_IMAGES_DIR / "does_not_exist.png"))
        self.assertFalse(res["success"])
        self.assertEqual(len(res["missing_fields"]), 5)

        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
            bad_path = Path(tf.name)
        try:
            bad_path.write_bytes(b"not-an-image")
            res_bad = extract_payment_data(str(bad_path))
            self.assertFalse(res_bad["success"])
            self.assertIn("error", res_bad)
        finally:
            bad_path.unlink(missing_ok=True)


class TestUploadService(unittest.TestCase):
    def test_valid_jpeg_and_png_uploads(self):
        jpeg_bytes = (TEST_IMAGES_DIR / "img2.jpeg").read_bytes()
        saved_jpeg = _save_upload_sync("img2.jpeg", jpeg_bytes)
        self.assertTrue(saved_jpeg.exists())
        evidence = retain_evidence(saved_jpeg, case_label="UNIT_TEST")
        self.assertTrue(evidence.exists())
        self.assertFalse(saved_jpeg.exists())
        evidence.unlink(missing_ok=True)

        blank = np.zeros((64, 64, 3), dtype=np.uint8)
        ok, buf = cv2.imencode(".png", blank)
        self.assertTrue(ok)
        saved_png = _save_upload_sync("valid.png", buf.tobytes())
        self.assertTrue(cleanup_temp_file(saved_png))
        self.assertFalse(saved_png.exists())

    def test_reject_invalid_uploads(self):
        jpeg_bytes = (TEST_IMAGES_DIR / "img2.jpeg").read_bytes()
        # Extension mismatch: payment.png actually contains JPEG magic bytes
        mismatch_bytes = (TEST_IMAGES_DIR / "payment.png").read_bytes()
        with self.assertRaises(ValueError):
            _save_upload_sync("payment.png", mismatch_bytes)

        # Path traversal
        with self.assertRaises(ValueError):
            _save_upload_sync("../../evil.jpeg", jpeg_bytes)

        # Unsupported extension
        with self.assertRaises(ValueError):
            _save_upload_sync("notes.txt", b"hello")

        # Empty upload
        with self.assertRaises(ValueError):
            _save_upload_sync("empty.jpg", b"")

        # Corrupted PNG bytes
        with self.assertRaises(ValueError):
            _save_upload_sync("corrupt.png", b"\x89PNG\r\n\x1a\nbad")

        # Oversized (>5MB)
        with self.assertRaises(ValueError):
            _save_upload_sync("huge.jpg", b"\xff\xd8\xff" + b"0" * (5 * 1024 * 1024 + 5))


class TestImageSecurityService(unittest.TestCase):
    def test_authentic_samples_low_risk(self):
        for fname in ("img2.jpeg", "img3.jpeg", "payment.png"):
            res = analyze_image_security(str(TEST_IMAGES_DIR / fname))
            self.assertFalse(res["flagged_for_review"], fname)
            self.assertEqual(res["risk_level"], "LOW")
            self.assertIn("does not by itself prove", res["disclaimer"])

    def test_tampered_patch_and_metadata_flagged(self):
        img = cv2.imread(str(TEST_IMAGES_DIR / "img2.jpeg"))
        tampered = img.copy()
        cv2.rectangle(tampered, (550, 265), (685, 330), (35, 35, 42), -1)
        cv2.putText(tampered, "5000", (560, 315), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (255, 255, 255), 3)
        ok, buf = cv2.imencode(".jpg", tampered, [int(cv2.IMWRITE_JPEG_QUALITY), 95])
        self.assertTrue(ok)

        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tf:
            p1 = Path(tf.name)
        try:
            p1.write_bytes(buf.tobytes())
            res1 = analyze_image_security(str(p1))
            self.assertTrue(res1["flagged_for_review"])
            self.assertGreaterEqual(res1["risk_score"], 40.0)
        finally:
            p1.unlink(missing_ok=True)

        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tf2:
            p2 = Path(tf2.name)
        try:
            raw = (TEST_IMAGES_DIR / "img2.jpeg").read_bytes() + b"\nAdobe Photoshop CC\n"
            p2.write_bytes(raw)
            res2 = analyze_image_security(str(p2))
            self.assertTrue(res2["flagged_for_review"])
            self.assertIn("EDITING_SOFTWARE_METADATA", [i["indicator"] for i in res2["indicators"]])
        finally:
            p2.unlink(missing_ok=True)


class TestDatabaseService(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp_dir.name) / "test_records.db"
        init_db(self.db_path)
        seed_sample_records(self.db_path)

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_seed_is_idempotent_and_parameterized(self):
        self.assertEqual(seed_sample_records(self.db_path), 0)
        records = list_payment_records(db_path=self.db_path)
        self.assertEqual(len(records), 4)

        by_tx = get_payment_record_by_reference(
            transaction_id="T2612121447356596253401", db_path=self.db_path
        )
        self.assertIsNotNone(by_tx)
        self.assertEqual(by_tx["amount"], 50.0)

        by_utr = get_payment_record_by_reference(utr="297865991846", db_path=self.db_path)
        self.assertIsNotNone(by_utr)
        self.assertEqual(by_utr["amount"], 30.0)

        sqli = get_payment_record_by_reference(
            transaction_id="' OR '1'='1", db_path=self.db_path
        )
        self.assertIsNone(sqli)


class TestVerificationAndEndpoints(unittest.TestCase):
    def test_all_four_outcomes_and_review_flag(self):
        # 1. VERIFIED
        v = verify_payment_against_db(
            {
                "transaction_id": "T2612121447356596253401",
                "utr": "451282223438",
                "amount": 50.0,
                "receiver_upi_id": "TEJASAIMANI@ybl",
                "timestamp": "02:47 PM on 12 Dec 2026",
                "payment_status": "SUCCESS",
            }
        )
        self.assertEqual(v["verification_status"], "VERIFIED")

        # 2. PENDING
        p = verify_payment_against_db(
            {
                "transaction_id": "T2612150900000000000001",
                "utr": "999888777666",
                "amount": 100.0,
                "receiver_upi_id": "merchant@ybl",
                "timestamp": "09:00 AM on 15 Dec 2026",
                "payment_status": "PENDING",
            }
        )
        self.assertEqual(p["verification_status"], "PENDING")

        # 3. NOT_FOUND
        nf = verify_payment_against_db(
            {
                "transaction_id": "T0000000000000000000000",
                "utr": "000000000000",
                "amount": 100.0,
                "receiver_upi_id": "unknown@ybl",
                "timestamp": "09:00 AM on 15 Dec 2026",
                "payment_status": "SUCCESS",
            }
        )
        self.assertEqual(nf["verification_status"], "NOT_FOUND")

        # 4. MISMATCH
        m = verify_payment_against_db(
            {
                "transaction_id": "T2612121447356596253401",
                "utr": "451282223438",
                "amount": 999.0,
                "receiver_upi_id": "wrong@ybl",
                "timestamp": "02:47 PM on 12 Dec 2026",
                "payment_status": "SUCCESS",
            }
        )
        self.assertEqual(m["verification_status"], "MISMATCH")
        self.assertIn("amount", m["mismatched_fields"])
        self.assertIn("receiver_upi_id", m["mismatched_fields"])

        # 5. FLAGGED_FOR_REVIEW when manipulation detected
        f = verify_payment_against_db(
            {
                "transaction_id": "T2612121447356596253401",
                "utr": "451282223438",
                "amount": 50.0,
                "receiver_upi_id": "TEJASAIMANI@ybl",
                "timestamp": "02:47 PM on 12 Dec 2026",
                "payment_status": "SUCCESS",
            },
            security_result={"flagged_for_review": True, "risk_score": 60.0},
        )
        self.assertEqual(f["verification_status"], "FLAGGED_FOR_REVIEW")
        self.assertEqual(f["database_outcome"], "VERIFIED")

    def test_fastapi_routes_registered(self):
        paths = set(app.openapi()["paths"].keys())
        self.assertIn("/", paths)
        self.assertIn("/verification/upload", paths)
        self.assertIn("/api/verify-payment", paths)

    def test_api_verify_payment_all_outcomes_and_invalid_upload(self):
        # VERIFIED via real screenshot img2.jpeg
        img2_bytes = (TEST_IMAGES_DIR / "img2.jpeg").read_bytes()
        res_verified = _run_sync(verify_payment(_make_upload("img2.jpeg", img2_bytes)))
        self.assertTrue(res_verified["success"])
        self.assertEqual(res_verified["verification_status"], "VERIFIED")
        self.assertFalse(res_verified["evidence_retained"])

        # PENDING via synthetic receipt matching pending DB record
        pending_png = _render_receipt_png(
            amount="100",
            upi_id="merchant@ybl",
            tx_id="T2612150900000000000001",
            utr="999888777666",
            timestamp="09:00 AM on 15 Dec 2026",
            status_text="Payment Pending",
        )
        res_pending = _run_sync(verify_payment(_make_upload("pending.png", pending_png)))
        self.assertEqual(res_pending["verification_status"], "PENDING")

        # NOT_FOUND via synthetic receipt with non-existent TX ID
        not_found_png = _render_receipt_png(
            amount="250",
            upi_id="nobody@ybl",
            tx_id="T2612151111111111111111",
            utr="111222333444",
            timestamp="11:00 AM on 15 Dec 2026",
            status_text="Transaction Successful",
        )
        res_nf = _run_sync(verify_payment(_make_upload("not_found.png", not_found_png)))
        self.assertEqual(res_nf["verification_status"], "NOT_FOUND")

        # MISMATCH via synthetic receipt with wrong amount for real TX ID
        mismatch_png = _render_receipt_png(
            amount="5000",
            upi_id="TEJASAIMANI@ybl",
            tx_id="T2612121447356596253401",
            utr="451282223438",
            timestamp="02:47 PM on 12 Dec 2026",
            status_text="Transaction Successful",
        )
        res_mis = _run_sync(verify_payment(_make_upload("mismatch.png", mismatch_png)))
        self.assertEqual(res_mis["verification_status"], "MISMATCH")
        self.assertTrue(res_mis["evidence_retained"])
        if res_mis["evidence_filename"]:
            (BACKEND_DIR / "uploads" / "evidence" / res_mis["evidence_filename"]).unlink(missing_ok=True)

        # FLAGGED_FOR_REVIEW via img2.jpeg with Photoshop metadata injected
        flagged_bytes = img2_bytes + b"\nAdobe Photoshop CC\n"
        res_flag = _run_sync(verify_payment(_make_upload("edited.jpeg", flagged_bytes)))
        self.assertEqual(res_flag["verification_status"], "FLAGGED_FOR_REVIEW")
        self.assertEqual(res_flag["database_outcome"], "VERIFIED")
        self.assertTrue(res_flag["evidence_retained"])
        if res_flag["evidence_filename"]:
            (BACKEND_DIR / "uploads" / "evidence" / res_flag["evidence_filename"]).unlink(missing_ok=True)

        # Invalid/corrupted upload raises HTTP 400
        with self.assertRaises(HTTPException) as ctx:
            _run_sync(verify_payment(_make_upload("bad.png", b"\x89PNG\r\n\x1a\nbad")))
        self.assertEqual(ctx.exception.status_code, 400)

        # Backward-compatible /verification/upload endpoint
        res_up = _run_sync(upload_payment_screenshot(_make_upload("img3.jpeg", (TEST_IMAGES_DIR / "img3.jpeg").read_bytes())))
        self.assertTrue(res_up["success"])


if __name__ == "__main__":
    unittest.main()
