import io
from PyPDF2 import PdfReader


def _try_pdf_ocr(file):
    try:
        from pdf2image import convert_from_bytes
        import pytesseract
    except ImportError:
        return ""

    try:
        file.stream.seek(0)
        pdf_bytes = file.read()
        pages = convert_from_bytes(pdf_bytes, dpi=220)
        return "\n".join(pytesseract.image_to_string(page) for page in pages)
    except Exception:
        return ""


def extract_text(file):
    filename = file.filename.lower()

    if filename.endswith(".pdf"):
        file.stream.seek(0)
        reader = PdfReader(file)
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        if len(text.strip()) >= 50:
            return text
        return _try_pdf_ocr(file) or text

    if filename.endswith(".txt"):
        file.stream.seek(0)
        return file.read().decode("utf-8", errors="ignore")

    if filename.endswith(".docx"):
        try:
            import docx
        except ImportError:
            return ""

        file.stream.seek(0)
        doc = docx.Document(io.BytesIO(file.read()))
        return "\n".join(para.text for para in doc.paragraphs)

    file.stream.seek(0)
    return file.read().decode("utf-8", errors="ignore")
