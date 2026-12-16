
from pathlib import Path

from services.ocr_service import extract_text_from_image

# Build the image path relative to this Python file
image_path = Path(__file__).resolve().parent / "test_images" / "payment.png"

try:
    extracted_text = extract_text_from_image(str(image_path))

    print("\n========== OCR RESULT ==========")
    print(extracted_text)
    print("================================")

except Exception as error:
    print("OCR Error:", error)
