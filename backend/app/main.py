
import re
from io import BytesIO
from typing import Optional

import fitz
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware


# ---------------------------------------------------------
# APPLICATION CONFIGURATION
# ---------------------------------------------------------

app = FastAPI(
    title="CSE Insight AI API",
    description="Financial report analysis for Colombo Stock Exchange companies",
    version="1.3.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MAX_FILE_SIZE = 20 * 1024 * 1024


# ---------------------------------------------------------
# FINANCIAL STATEMENT PATTERNS
# ---------------------------------------------------------

STATEMENT_PATTERNS = {
    "Statement of Financial Position": [
        r"statement\s+of\s+financial\s+position",
        r"statement\s+of\s+assets\s+and\s+liabilities",
    ],

    "Statement of Profit or Loss": [
        r"statement\s+of\s+profit\s+or\s+loss",
        r"income\s+statement",
        r"statement\s+of\s+profit\s+and\s+loss",
    ],

    "Statement of Comprehensive Income": [
        r"statement\s+of\s+comprehensive\s+income",
    ],

    "Statement of Cash Flows": [
        r"statement\s+of\s+cash\s+flows?",
        r"cash\s+flow\s+statement",
    ],

    "Statement of Changes in Equity": [
        r"statement\s+of\s+changes\s+in\s+equity",
    ],
}


# These phrases usually indicate that a page is not
# a main financial statement page.

EXCLUDED_HEADINGS = [
    r"table\s+of\s+contents",
    r"notes?\s+to\s+the\s+financial\s+statements",
    r"notes?\s+to\s+the\s+accounts",
    r"independent\s+auditor",
    r"auditor'?s?\s+report",
    r"directors'?[\s']+responsibility",
    r"corporate\s+governance",
    r"risk\s+management",
]


# Financial words used as supporting evidence.

FINANCIAL_TERMS = [
    "revenue",
    "cost of sales",
    "gross profit",
    "operating profit",
    "profit before tax",
    "profit for the year",
    "total assets",
    "total equity",
    "total liabilities",
    "current assets",
    "current liabilities",
    "non-current assets",
    "non-current liabilities",
    "cash flows from operating activities",
    "cash flows from investing activities",
    "cash flows from financing activities",
    "share capital",
    "retained earnings",
    "other comprehensive income",
    "finance costs",
    "earnings per share",
]


# ---------------------------------------------------------
# TEXT PROCESSING
# ---------------------------------------------------------

def normalize_text(text: str) -> str:
    """Normalize text extracted from a PDF."""

    text = text.lower()

    text = text.replace("\u2019", "'")
    text = text.replace("\u2018", "'")
    text = text.replace("\u2013", "-")
    text = text.replace("\u2014", "-")

    text = re.sub(r"\s+", " ", text)

    return text.strip()


def get_page_text(pdf: fitz.Document, page_number: int) -> str:
    """Get text from a 1-based PDF page number."""

    return pdf[page_number - 1].get_text("text")


def get_top_lines(text: str, number_of_lines: int = 15) -> str:
    """Return the first lines of a page."""

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    return "\n".join(lines[:number_of_lines])


def has_excluded_heading(text: str) -> bool:
    """
    Reject pages whose opening text indicates that they
    belong to the contents, notes, audit report, etc.
    """

    top_text = normalize_text(get_top_lines(text, 15))

    return any(
        re.search(pattern, top_text)
        for pattern in EXCLUDED_HEADINGS
    )


# ---------------------------------------------------------
# STATEMENT HEADING DETECTION
# ---------------------------------------------------------

def find_statement_heading(
    text: str,
    number_of_lines: int = 15,
) -> Optional[str]:
    """
    Search for a statement title near the beginning of a page.

    Returns the statement category or None.
    """

    top_text = normalize_text(
        get_top_lines(text, number_of_lines)
    )

    if not top_text:
        return None

    # Check the more specific comprehensive income title first.
    # This prevents it being confused with profit or loss.

    check_order = [
        "Statement of Comprehensive Income",
        "Statement of Financial Position",
        "Statement of Changes in Equity",
        "Statement of Cash Flows",
        "Statement of Profit or Loss",
    ]

    for category in check_order:
        patterns = STATEMENT_PATTERNS[category]

        for pattern in patterns:
            if re.search(pattern, top_text):
                return category

    return None


# ---------------------------------------------------------
# FINANCIAL TABLE EVIDENCE
# ---------------------------------------------------------

def count_financial_terms(text: str) -> int:
    """Count distinct financial terms appearing on a page."""

    normalized = normalize_text(text)

    return sum(
        1
        for term in FINANCIAL_TERMS
        if term in normalized
    )


def count_numeric_lines(text: str) -> int:
    """Count lines containing numbers."""

    count = 0

    for line in text.splitlines():
        line = line.strip()

        if not line:
            continue

        if re.search(r"\d[\d,]*(?:\.\d+)?", line):
            count += 1

    return count


def has_financial_table_evidence(text: str) -> bool:
    """
    Check whether a page contains enough financial information
    to be considered a financial statement page.
    """

    financial_terms = count_financial_terms(text)
    numeric_lines = count_numeric_lines(text)

    return (
        financial_terms >= 2
        or numeric_lines >= 8
    )


# ---------------------------------------------------------
# MAIN STATEMENT PAGE DETECTION
# ---------------------------------------------------------

def is_likely_main_statement_page(
    text: str,
    category: str,
) -> bool:
    """
    Determine whether a page is likely to be the first page
    of a financial statement.
    """

    if not text.strip():
        return False

    if has_excluded_heading(text):
        return False

    heading = find_statement_heading(text)

    if heading != category:
        return False

    if not has_financial_table_evidence(text):
        return False

    return True


# ---------------------------------------------------------
# CONTINUATION PAGE DETECTION
# ---------------------------------------------------------

def is_likely_continuation_page(
    text: str,
    category: str,
) -> bool:
    """
    Detect a page that may continue a financial statement.

    Continuation pages do not always repeat the statement title.
    """

    if not text.strip():
        return False

    if has_excluded_heading(text):
        return False

    # If another statement starts on this page,
    # do not treat it as a continuation.

    heading = find_statement_heading(text)

    if heading is not None:
        return False

    numeric_lines = count_numeric_lines(text)
    financial_terms = count_financial_terms(text)

    # Continuation pages should contain substantial
    # numerical table information.

    if numeric_lines >= 8:
        return True

    if numeric_lines >= 5 and financial_terms >= 2:
        return True

    return False


# ---------------------------------------------------------
# COMPLETE STATEMENT DETECTION
# ---------------------------------------------------------

def detect_statement_pages(pdf: fitz.Document) -> dict:
    """
    Detect main statement pages and continuation pages.

    Page numbers returned by this function are 1-based PDF
    page numbers, not printed report page numbers.
    """

    page_count = len(pdf)

    page_texts = {
        page_number: get_page_text(pdf, page_number)
        for page_number in range(1, page_count + 1)
    }

    results = {}

    for category in STATEMENT_PATTERNS:

        main_pages = []

        # Step 1: Find the main statement pages.

        for page_number, text in page_texts.items():

            if is_likely_main_statement_page(
                text,
                category,
            ):
                main_pages.append(page_number)

        # Step 2: Find continuation pages.

        included_pages = set(main_pages)

        for main_page in main_pages:

            # Look at the next two pages.
            # Stop when a page does not look like a continuation.

            for next_page in range(
                main_page + 1,
                min(main_page + 3, page_count + 1),
            ):

                next_text = page_texts[next_page]

                if is_likely_continuation_page(
                    next_text,
                    category,
                ):
                    included_pages.add(next_page)

                else:
                    break

        sorted_pages = sorted(included_pages)

        continuation_pages = [
            page
            for page in sorted_pages
            if page not in main_pages
        ]

        results[category] = {
            "found": len(main_pages) > 0,
            "main_pages": main_pages,
            "continuation_pages": continuation_pages,
            "all_pages": sorted_pages,
        }

    return results


# ---------------------------------------------------------
# PDF UPLOAD VALIDATION
# ---------------------------------------------------------

async def read_and_validate_pdf(file: UploadFile) -> bytes:
    """Validate an uploaded PDF and return its bytes."""

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="No filename provided.",
        )

    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported.",
        )

    file_bytes = await file.read()

    if len(file_bytes) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File is too large. Maximum size is 20 MB.",
        )

    if not file_bytes.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is not a valid PDF.",
        )

    return file_bytes


def open_pdf(file_bytes: bytes) -> fitz.Document:
    """Open PDF bytes using PyMuPDF."""

    try:
        return fitz.open(
            stream=BytesIO(file_bytes),
            filetype="pdf",
        )

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=f"Could not open PDF: {str(error)}",
        )


# ---------------------------------------------------------
# BASIC ENDPOINTS
# ---------------------------------------------------------

@app.get("/")
def root():
    return {
        "message": "Welcome to CSE Insight AI API",
        "status": "running",
        "version": "1.3.0",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "message": "CSE Insight AI backend is running",
    }


@app.get("/api/companies")
def get_companies():
    return [
        {
            "id": 1,
            "name": "John Keells PLC",
            "symbol": "JKH",
            "sector": "Diversified",
        },
        {
            "id": 2,
            "name": "Commercial Bank of Ceylon PLC",
            "symbol": "COMB",
            "sector": "Banking",
        },
        {
            "id": 3,
            "name": "Dialog Axiata PLC",
            "symbol": "DIAL",
            "sector": "Telecommunications",
        },
    ]


# ---------------------------------------------------------
# PDF UPLOAD ENDPOINT
# ---------------------------------------------------------

@app.post("/api/reports/upload")
async def upload_report(file: UploadFile = File(...)):

    file_bytes = await read_and_validate_pdf(file)

    pdf = open_pdf(file_bytes)

    try:
        page_count = len(pdf)

        extracted_text = "\n".join(
            page.get_text("text")
            for page in pdf
        )

        return {
            "message": "PDF uploaded and processed successfully.",
            "filename": file.filename,
            "page_count": page_count,
            "extracted_characters": len(extracted_text),
            "text_preview": extracted_text[:2000],
        }

    finally:
        pdf.close()


# ---------------------------------------------------------
# FIND FINANCIAL STATEMENTS ENDPOINT
# ---------------------------------------------------------

@app.post("/api/reports/find-statements")
async def find_statements(file: UploadFile = File(...)):

    file_bytes = await read_and_validate_pdf(file)

    pdf = open_pdf(file_bytes)

    try:
        # Correct page count: count the actual PDF pages.

        page_count = len(pdf)

        detection = detect_statement_pages(pdf)

        sections_found = [
            category
            for category, details in detection.items()
            if details["found"]
        ]

        return {
            "message": "Statement detection completed.",
            "filename": file.filename,
            "total_pages_scanned": page_count,
            "sections_found": sections_found,
            "detection_results": detection,
        }

    finally:
        pdf.close()


# ---------------------------------------------------------
# EXTRACT FINANCIAL STATEMENT TEXT ENDPOINT
# ---------------------------------------------------------

@app.post("/api/reports/extract-statements")
async def extract_statements(file: UploadFile = File(...)):

    file_bytes = await read_and_validate_pdf(file)

    pdf = open_pdf(file_bytes)

    try:
        detection = detect_statement_pages(pdf)

        extracted_statements = {}

        for category, details in detection.items():

            pages = []

            for page_number in details["all_pages"]:

                page_text = get_page_text(
                    pdf,
                    page_number,
                )

                pages.append({
                    "pdf_page": page_number,
                    "text": page_text,
                })

            extracted_statements[category] = {
                "found": details["found"],
                "main_pages": details["main_pages"],
                "continuation_pages": details["continuation_pages"],
                "all_pages": pages,
            }

        return {
            "message": "Statement extraction completed.",
            "filename": file.filename,
            "total_pages": len(pdf),
            "statements": extracted_statements,
        }

    finally:
        pdf.close()


# ---------------------------------------------------------
# DEBUG ENDPOINT
# ---------------------------------------------------------

@app.post("/api/reports/debug-pages")
async def debug_pages(file: UploadFile = File(...)):

    file_bytes = await read_and_validate_pdf(file)

    pdf = open_pdf(file_bytes)

    try:
        page_count = len(pdf)

        # These pages help us compare correct statement pages
        # with pages that the previous detector incorrectly selected.

        pages_to_check = [
            116, 117, 118, 119, 120, 121, 122,
            148, 152, 154, 160, 163,
        ]

        results = []

        for page_number in pages_to_check:

            if page_number > page_count:
                continue

            text = get_page_text(
                pdf,
                page_number,
            )

            results.append({
                "pdf_page": page_number,
                "text_preview": text[:1800],
                "detected_heading": find_statement_heading(text),
                "excluded_page": has_excluded_heading(text),
                "financial_term_count": count_financial_terms(text),
                "numeric_line_count": count_numeric_lines(text),
            })

        return {
            "message": "PDF debug inspection completed.",
            "filename": file.filename,
            "total_pages": page_count,
            "debug_pages": results,
        }

    finally:
        pdf.close()
