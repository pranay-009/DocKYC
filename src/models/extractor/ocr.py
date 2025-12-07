from paddleocr import PaddleOCR
from typing import Optional


class OCRExtractor:
    """
    Handles OCR extraction using PaddleOCR.
    """

    def __init__(
        self,
        use_doc_orientation_classify: bool = False,
        use_doc_unwarping: bool = False,
        use_textline_orientation: bool = False,
    ):
        self.ocr = PaddleOCR(
            use_doc_orientation_classify=use_doc_orientation_classify,
            use_doc_unwarping=use_doc_unwarping,
            use_textline_orientation=use_textline_orientation,
        )

    def extract_text(self, image_path: str) -> str:
        """
        Performs OCR on the given image file and returns extracted text as a string.
        """
        try:
            result = self.ocr.predict(image_path)
            extracted_text = []

            if not result :
                return ""
            ocr_output = result[0]  # PaddleOCR returns list of pages
            
            # Extract recognized text list
            rec_texts = ocr_output.get("rec_texts", [])

            # Clean EMPTY or garbage entries
            cleaned_text = [t for t in rec_texts if t and t.strip()]

            # Join into one string
            final_text = "\n".join(cleaned_text)
            return final_text
        except Exception as e:
            return f"OCR Failed: {str(e)}"



# if __name__ =="__main__":

#     extractor = OCRExtractor()
#     result = extractor.extract_text("/Users/pranaysaha/Developer/AI-Project/Doc-KYC/data/PanCard.jpeg")
#     print(result)