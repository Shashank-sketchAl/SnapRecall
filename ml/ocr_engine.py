
import easyocr

# Load the OCR model only once.
_reader = None


def get_reader():
    global _reader

    if _reader is None:
        _reader = easyocr.Reader(
            ["en"],
            gpu=False
        )

    return _reader


def extract_text(image_path):
    reader = get_reader()

    results = reader.readtext(
        str(image_path),
        detail=0,
        paragraph=True
    )

    extracted_text = "\n".join(results)

    return extracted_text.strip()
