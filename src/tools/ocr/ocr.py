import requests
import os
# from dotenv import load_dotenv

# load_dotenv()

IP = os.getenv("IP","http://localhost:8000")
def ocr_extraction(file_path: str) -> str:
    """
    Calls the FastAPI OCR service and returns extracted text.
    """
    url = f"{IP}/extract-ocr/"  # OCR endpoint
    
    with open(file_path, "rb") as f:
        files = {"file": (file_path, f, "image/jpeg")}
        response = requests.post(url, files=files)

    if response.status_code != 200:
        raise Exception(f"OCR API error: {response.text}")

    data = response.json()
    return data.get("extracted_text", "")
