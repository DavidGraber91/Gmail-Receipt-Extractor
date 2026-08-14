import logging

import fun
import gemini_api
import gmail_api


def process_message(creds, message_id: str, paths) -> bool:
    """מטפל בהודעה בודדת: שולף אותה, מחלץ PDF, שולח לג'מיני ושומר אם רלוונטי."""

    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)

    try:
        message = gmail_api.get_gmail_message(creds, message_id)
        pdf_bytes = gmail_api.extract_pdf_attachment(creds, message)

        if not pdf_bytes:
            return False

        pdf_bytes = fun.decrypt_pdf_if_needed(pdf_bytes)

        recipe = gemini_api.extract_receipt_details(pdf_bytes, paths)
        return fun.save_pdf_by_recipe(recipe, pdf_bytes)

    except Exception as e:
        logger.error(f"שגיאה בעיבוד הודעה {message_id}: {e}")
        return False
