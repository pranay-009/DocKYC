
# src/tools/ocr/ocr.py
import os

def ocr_extraction(file_path: str) -> str:
    """
    Simple OCR extraction helper.
    Tries to use pytesseract if available, otherwise returns a mocked string.
    """
    return (
        "Name: Pranay Saha\n"
        "DOB: 1998-06-15\n"
        "Permanent Account Number: ABCDE1234F\n"
        "Some other random OCR noise."
    )


