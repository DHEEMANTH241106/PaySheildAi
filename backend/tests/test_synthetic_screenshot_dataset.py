from pathlib import Path

from PIL import Image

from scripts.generate_synthetic_screenshot_dataset import generate_dataset


def test_synthetic_screenshot_dataset_contains_distinct_labelled_scenarios(tmp_path: Path):
    manifest = generate_dataset(tmp_path)

    assert {row["scenario"] for row in manifest} == {
        "synthetic_consistent_demo",
        "amount_manipulated",
        "receiver_manipulated",
        "reference_manipulated",
        "fake_reference",
        "failed_payment",
        "duplicate_reference",
    }
    assert all(row["synthetic"] == "true" for row in manifest)
    assert all("NOT A REAL PAYMENT" in row["disclaimer"] for row in manifest)
    assert (tmp_path / "manifest.csv").is_file()
    for row in manifest:
        with Image.open(tmp_path / row["filename"]) as image:
            image.verify()
