# Paper Format Checker Backend

FastAPI backend for paper format checking.

## Requirements

- Python 3.10+
- FastAPI
- python-docx
- PyMuPDF
- Uvicorn

## Setup

```bash
cd backend
pip install -r requirements.txt
```

## Run

```bash
uvicorn main:app --reload --port 8000
```

## API Endpoints

- `POST /parse/docx` - Parse Word document
- `POST /parse/pdf` - Parse PDF document
- `POST /check/format` - Check format against requirements
