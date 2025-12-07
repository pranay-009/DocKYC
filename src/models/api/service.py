
from fastapi import FastAPI, UploadFile, File, HTTPException
import shutil
import uuid
import os

from extractor.ocr import OCRExtractor

app = FastAPI()

# Create extractor instance
ocr_extractor = OCRExtractor()


@app.post("/extract-ocr/")
async def extract_ocr(file: UploadFile = File(...)):
    """
    Upload an image and get extracted OCR text.
    """
    try:
        # Generate temp file path
        file_ext = file.filename.split(".")[-1]
        temp_filename = f"{uuid.uuid4()}.{file_ext}"
        temp_filepath = f"./temp/{temp_filename}"

        os.makedirs("./temp", exist_ok=True)

        # Save uploaded file locally
        with open(temp_filepath, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Run OCR
        extracted_text = ocr_extractor.extract_text(temp_filepath)

        # Cleanup
        os.remove(temp_filepath)

        return {"extracted_text": extracted_text}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
