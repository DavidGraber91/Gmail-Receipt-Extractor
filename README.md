# Gmail-Receipt-Extractor
An automation pipeline that scans Gmail messages with attachments, identifies receipts and invoices using the **Gemini API**, and saves them organized by company and date into a local documents folder.


## How It Works

1. **`gmail_api.py`** — Connects to the Gmail API (read-only OAuth scope), fetches all messages with attachments since the last run, and extracts PDF files from them.
2. **`fun.py`** — Decrypts password-protected PDFs (password from `.env`), locates existing destination folders (`find_leaf_directories`), and saves each file to the path/name returned by Gemini.
3. **`gemini_api.py`** — Sends the PDF to Gemini, along with the list of existing folders, and receives back a structured `Recipe` object (Pydantic): whether it's a relevant receipt/invoice, which company, the save path, filename, and date.
4. **`Thread.py`** — Handles a single message end-to-end (fetch → decrypt → send to Gemini → save).
5. **`main.py`** — Runs the whole process in parallel across all messages using a `ThreadPoolExecutor`, and updates the last-run timestamp so the next run only scans new messages.

## Installation

```bash
pip install -r requirements.txt
```

Additional system-level dependency (fallback for decrypting PDFs that pypdf can't handle):

```bash
# Ubuntu/Debian
sudo apt install qpdf

# macOS
brew install qpdf
```

## Required Setup

### 1. Gmail API Credentials
Create a project in the [Google Cloud Console](https://console.cloud.google.com/), enable the Gmail API, and create an OAuth Client ID of type "Desktop app". Download the file and save it in the project root as:
