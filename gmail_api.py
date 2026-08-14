import base64
import ctypes
import time
import logging
from typing import List

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import os.path


SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


def get_credentials():
    creds = None

    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    # If there are no (valid) credentials available, let the user log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)
        # Save the credentials for the next run
        with open("token.json", "w") as token:
            token.write(creds.to_json())

    return creds



def get_attachment_message_ids(creds, start_time_seconds = 0) -> List[str]:
    """
    Returns a list of message IDs for all Gmail messages received between
    start_time_seconds (Unix timestamp in seconds) and the current time,
    that contain at least one attachment.

    :param start_time_seconds: Start date as a Unix timestamp in seconds.
    :param service: An already-built Gmail API service object, e.g.:
                     googleapiclient.discovery.build("gmail", "v1", credentials=creds)
    :return: A list of Gmail message IDs.
    """

    service = None
    try:
        # Call the Gmail API
        service = build("gmail", "v1", credentials=creds)

    except HttpError as error:
        logging.error(f"Gmail API error in get_attachment_message_ids: {error}")
        raise


    query = ""
    if start_time_seconds != 0:
        now_seconds = int(time.time())
        query = f"after:{start_time_seconds} before:{now_seconds} "

    query += "has:attachment"

    message_ids: List[str] = []
    page_token = None

    try:
        while True:
            response = (
                service.users()
                .messages()
                .list(userId="me", q=query, pageToken=page_token, maxResults=500)
                .execute()
            )

            messages = response.get("messages", [])
            message_ids.extend(msg["id"] for msg in messages)

            page_token = response.get("nextPageToken")
            if not page_token:
                break
    except HttpError as error:
        logging.error(f"Gmail API error in get_attachment_message_ids: {error}")
        raise

    return message_ids

def get_gmail_message(creds, message_id, user_id='me', format='full'):
    """
    Retrieve a single email message from the Gmail API.

    Args:
        service: An authorized Gmail API service instance
                 (created via googleapiclient.discovery.build('gmail', 'v1', credentials=creds)).
        message_id (str): The ID of the message to retrieve.
        user_id (str, optional): The user's email address, or 'me' for the
                                  authenticated user. Defaults to 'me'.
        format (str, optional): The format to return the message in.
                                 One of 'full', 'metadata', 'minimal', or 'raw'.
                                 Defaults to 'full'.

    Returns:
        dict: The Gmail message resource, containing fields such as
              'id', 'threadId', 'labelIds', 'snippet', and 'payload'
              (which holds headers, body, and MIME parts).

    Raises:
        googleapiclient.errors.HttpError: If the API request fails
              (e.g., invalid message_id, insufficient permissions, or
              network/auth issues).
    """

    service = None
    try:
        # Call the Gmail API
        service = build("gmail", "v1", credentials=creds)

        message = service.users().messages().get(
            userId=user_id,
            id=message_id,
            format=format
        ).execute()
        return message

    except Exception as error:
        logging.error(f"Gmail API error in get_gmail_message: {error}")
        raise

def extract_pdf_attachment(creds, message, user_id='me'):
    """
    Extract the first PDF attachment from a Gmail message object.

    Args:
        service: An authorized Gmail API service instance
                 (created via googleapiclient.discovery.build('gmail', 'v1', credentials=creds)).
        message (dict): The Gmail message resource (as returned by
                         users().messages().get(), with format='full').
        user_id (str, optional): The user's email address, or 'me' for the
                                  authenticated user. Defaults to 'me'.

    Returns:
        dict or None: If a PDF attachment is found, returns a dict with:
            - 'filename' (str): The attachment's filename.
            - 'data' (bytes): The raw decoded PDF file content.
        Returns None if no PDF attachment exists in the message.

    Raises:
        googleapiclient.errors.HttpError: If fetching the attachment data fails.
    """

    service = None
    try:
        # Call the Gmail API
        service = build("gmail", "v1", credentials=creds)

    except HttpError as error:
        logging.error(f"Gmail API error in extract_pdf_attachment: {error}")
        raise

    payload = message.get('payload', {})


    for part in find_parts(payload):
        filename = part.get('filename', '')
        mime_type = part.get('mimeType', '')

        is_pdf = filename.lower().endswith('.pdf') or mime_type == 'application/pdf'
        if not is_pdf:
            continue

        body = part.get('body', {})
        attachment_id = body.get('attachmentId')

        if attachment_id:
            # Large attachments are stored separately and fetched by ID

            try:
                attachment = service.users().messages().attachments().get(
                    userId=user_id,
                    messageId=message['id'],
                    id=attachment_id
                ).execute()
            except HttpError as error:
                logging.error(f"Gmail API error in extract_pdf_attachment: {error}")
                raise

            data = attachment.get('data')
        else:
            # Small attachments may be embedded directly in the part body
            data = body.get('data')

        data = base64.urlsafe_b64decode(data)


        return data

    return None

def find_parts(part):
    """Recursively yield all parts, including nested multipart sections."""
    yield part
    for sub_part in part.get('parts', []):
        yield from find_parts(sub_part)

