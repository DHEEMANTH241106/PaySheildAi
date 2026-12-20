
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException

from services.upload_service import validate_and_save_upload

router = APIRouter(
    prefix="/verification",
    tags=["Payment Verification"]
)


@router.post("/upload")
async def upload_payment_screenshot(
    file: UploadFile = File(...)
):
    
    temp_path = None

    try:
        # Validate and temporarily save screenshot
        temp_path = await validate_and_save_upload(file)

        return {
            "success": True,
            "message": "Screenshot uploaded and validated successfully.",
            "filename": temp_path.name
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred during upload."
        )

    finally:
        # Always delete temporary file
        if temp_path and temp_path.exists():
            temp_path.unlink()

        await file.close()
