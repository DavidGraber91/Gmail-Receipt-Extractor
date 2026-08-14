import concurrent.futures
import logging

import Thread
import fun
import gmail_api
import gemini_api
from fun import save_pdf_by_recipe

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main(max_workers: int = 10) -> int:
    creds = gmail_api.get_credentials()
    last_time = fun.get_time_and_update()

    path = fun.find_leaf_directories("../מסמכים")

    message_ids = gmail_api.get_attachment_message_ids(creds, last_time)
    logger.info(f"נמצאו {len(message_ids)} הודעות עם קבצים מצורפים")

    saved_count = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_id = {
            executor.submit(Thread.process_message, creds, msg_id, path): msg_id
            for msg_id in message_ids
        }

        for future in concurrent.futures.as_completed(future_to_id):
            if future.result():
                saved_count += 1

    logger.info(f"נשמרו בהצלחה {saved_count} מתוך {len(message_ids)} הודעות")
    return saved_count


if __name__ == "__main__":
    main()