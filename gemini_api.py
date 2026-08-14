import logging
import os
import base64
from typing import Any, List, Dict

from fun import Recipe

from dotenv import load_dotenv
from google import genai

load_dotenv()  # loads variables from a .env file in the working directory



def extract_receipt_details(data: bytes, paths: List[Dict]) -> Any | None:
    """
    Send a PDF's raw bytes to Gemini and return structured receipt/invoice details.

    Args:
        data: Raw bytes of the PDF file (e.g. from open(path, "rb").read()).

    Returns:
        A Recipe instance parsed from Gemini's JSON response.

    Raises:
        ValueError: If GOOGLE_API_KEY is missing from the environment.
    """
    if not os.getenv("GOOGLE_API_KEY"):
        raise ValueError(
            "GOOGLE_API_KEY is not set. Add it to a .env file: GOOGLE_API_KEY=your_key_here"
        )

    encoded_data = base64.b64encode(data)

    try:

        client = genai.Client()

        interaction = client.interactions.create(
            model="gemini-3.1-flash-lite",
            input=paths +
                [
                {
                    "type": "document",
                    "data": encoded_data,
                    "mime_type": "application/pdf",
                },
                {
                    "type": "text",
                    "text": "תבדוק האם זה קבלה או חשבונית או מסמך דומה ותחזיר פירוט מאיזה חברה ואיזה תאריך",
                },
            ],
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": Recipe.model_json_schema(),
            },
        )

        return Recipe.model_validate_json(interaction.output_text)

    except Exception as error:
        logging.error(f"Gemini_API error in extract_receipt_details: {error}")
        raise
