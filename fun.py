import io
import logging
from enum import Enum
from pathlib import Path
from pydantic import BaseModel, Field
from pypdf import PdfReader, PdfWriter
import os
import time

class Company(str, Enum):
    HOT = "הוט"
    ELECTRIC_COMPANY = "חברת החשמל"
    OPEN_UNIVERSITY = "האוניברסיטה הפתוחה"
    OTHER = "אחר"
    BNOT_VIZNITZ = "בנות ויזניץ"
    RIMON = "רימון"
    PARTNER = "פרטנר"

class Recipe(BaseModel):
    is_reception: bool = Field(description="Is this a relevant document for identification?")
    company: Company = Field(description="From which company?")
    filename: str = Field(
        description="""A short descriptive name in he, e.g. 'receipt for a Hadas water bar'.
                    If it is a company that has a private route and it is a monthly recurring document, 
                    a date in MM.YY format is sufficient."""
    )
    path : str = Field(description="The path corresponding to the file from the list of paths attached")
    date: str = Field(description="The date in MM.YY format")


def get_time_and_update():
    filepath = ".temp/time_log.txt"  # הנתיב הקבוע לקובץ

    if os.path.exists(filepath):
        with open(filepath, "r") as f:
            content = f.read().strip()
        try:
            result = float(content)
        except ValueError:
            result = 0
    else:
        result = 0

    folder = Path(".temp")
    folder.mkdir(parents=True, exist_ok=True)

    with open(filepath, "w") as f:
        f.write(str(time.time()))

    return result


def _sanitize(name: str) -> str:
    """Strip characters that are invalid in file/folder names."""
    invalid = '\\/:*?"<>|'
    return "".join(c for c in name if c not in invalid).strip()


def save_pdf_by_recipe(recipe: Recipe, pdf_bytes: bytes, base_dir: str = "../מסמכים") -> bool:
    """
    Save a PDF to disk based on the extracted recipe details.

    If recipe.is_reception is False, nothing is saved and False is returned.
    If company is OTHER, the file is saved in a dedicated folder, named after
    `recipe.filename`. Otherwise it's saved in a folder named after the
    company, with `recipe.date` as the filename.

    Args:
        recipe: A Recipe instance (e.g. the output of
            gemini_api.extract_receipt_details), with fields
            is_reception, company, filename, date.
        pdf_bytes: raw PDF bytes, e.g. from base64.urlsafe_b64decode(...).
        base_dir: root directory under which company/other folders are created.

    Returns:
        True if the file was saved, False if is_reception was False.
    """

    if not recipe.is_reception:
        return False

    company = recipe.company
    date = recipe.date
    filename = recipe.filename

    # if company == Company.OTHER:
    #     folder = Path(base_dir) / "שונות"
    #     file_name = f"{_sanitize(filename)}.pdf"
    # elif company == Company.OPEN_UNIVERSITY:
    #     folder = Path(base_dir) / _sanitize(company)
    #     file_name = f"{_sanitize(filename)}.pdf"
    # else:
    #     folder = Path(base_dir) / _sanitize(company)
    #     file_name = f"{_sanitize(date)}.pdf"

    folder = Path(recipe.path)
    file_name = f"{_sanitize(filename)}.pdf"



    folder.mkdir(parents=True, exist_ok=True)
    file_path = folder / file_name

    try:
        with open(file_path, "wb") as f:
            f.write(pdf_bytes)

    except Exception as error:
        logging.error(f"Gmail API error in get_attachment_message_ids: {error}")
        raise

    return True


def decrypt_pdf_if_needed(data: bytes) -> bytes:
    """
    Return PDF bytes with no password protection, so they can be sent to Gemini.

    If the PDF is encrypted, it's decrypted using PDF_PASSWORD from the
    environment (.env file), and a new password-free PDF is built and
    returned as bytes. If the PDF isn't encrypted, the original bytes
    are returned unchanged.

    Args:
        data: Raw bytes of the (possibly encrypted) PDF.

    Returns:
        Raw bytes of a PDF with no password protection.

    Raises:
        ValueError: If the PDF is encrypted but PDF_PASSWORD is missing
            from the environment, or if the password is incorrect.
    """
    reader = PdfReader(io.BytesIO(data))

    if not reader.is_encrypted:
        return data

    password = os.getenv("PDF_PASSWORD")
    if not password:
        raise ValueError(
            "PDF_PASSWORD is not set. Add it to a .env file: PDF_PASSWORD=your_password_here"
        )

    if reader.decrypt(password) == 0:
        raise ValueError("Incorrect PDF password")

    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)

    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()



def find_leaf_directories(root_path):
    """
    Return a list of full paths to all leaf directories under root_path.
    A leaf directory is one that contains no subdirectories (it may still contain files).
    """
    leaf_dirs = []
    for dirpath, dirnames, filenames in os.walk(root_path):
        if not dirnames:
            leaf_dirs.append({"type": "text", "text": dirpath})
    return leaf_dirs
