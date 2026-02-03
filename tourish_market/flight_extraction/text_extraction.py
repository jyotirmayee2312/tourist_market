# text_extraction.py
import io
import fitz
from pdf2image import convert_from_path
from aws_clients import textract

def extract_text_fitz(pdf_path: str) -> str:
    try:
        doc = fitz.open(pdf_path)
        return " ".join(page.get_text() for page in doc).strip()
    except Exception:
        return ""

def extract_text_textract(pdf_path: str) -> str:
    images = convert_from_path(pdf_path)
    text = []

    for img in images:
        buf = io.BytesIO()
        img.save(buf, format="PNG")

        response = textract.detect_document_text(
            Document={"Bytes": buf.getvalue()}
        )

        lines = [
            b["Text"]
            for b in response["Blocks"]
            if b["BlockType"] == "LINE"
        ]
        text.append(" ".join(lines))

    return " ".join(text)

def extract_text(pdf_path: str) -> tuple[str, str]:
    text = extract_text_fitz(pdf_path)
    if len(text) > 20:
        return text, "FITZ"

    return extract_text_textract(pdf_path), "TEXTRACT"
