"""
Paper Format Checker Backend
FastAPI server for parsing and checking paper formats.
"""
import os
import io
from typing import Optional, List, Any
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import aiofiles

# Document parsing
from docx import Document
import fitz  # PyMuPDF

app = FastAPI(
    title="Paper Format Checker API",
    description="API for parsing and checking academic paper formats",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with specific origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================== Models ====================

class Paragraph(BaseModel):
    index: int
    text: str
    style_name: Optional[str] = None
    font_name: Optional[str] = None
    font_size: Optional[float] = None
    is_bold: bool = False
    is_italic: bool = False
    alignment: Optional[str] = None
    line_spacing: Optional[float] = None
    indent_first_line: Optional[float] = None


class DocumentMetadata(BaseModel):
    title: Optional[str] = None
    author: Optional[str] = None
    page_count: int = 0
    word_count: int = 0


class PageLayout(BaseModel):
    orientation: str = "portrait"
    paper_type: Optional[str] = None
    margins: dict = {}


class ParsedDocument(BaseModel):
    content: str
    paragraphs: List[Paragraph]
    metadata: DocumentMetadata
    page_layout: PageLayout


class FormatRequirement(BaseModel):
    font_body: Optional[str] = None
    font_size_body: Optional[float] = None
    font_heading: Optional[str] = None
    font_size_heading1: Optional[float] = None
    font_size_heading2: Optional[float] = None
    line_spacing: Optional[float] = None
    indent_first_line: Optional[float] = None
    margin_top: Optional[float] = None
    margin_bottom: Optional[float] = None
    margin_left: Optional[float] = None
    margin_right: Optional[float] = None


class FormatIssue(BaseModel):
    paragraph_index: int
    content_preview: str
    issue_type: str
    expected: str
    actual: str
    severity: str
    suggestion: str


class FormatCheckResult(BaseModel):
    total_issues: int
    critical_count: int
    major_count: int
    minor_count: int
    issues: List[FormatIssue]


# ==================== Helper Functions ====================

def parse_docx_content(file_bytes: bytes) -> ParsedDocument:
    """Parse Word document and extract formatting information."""
    doc = Document(io.BytesIO(file_bytes))

    paragraphs = []
    content_parts = []

    for i, para in enumerate(doc.paragraphs):
        text = para.text.strip()
        if not text:
            continue

        content_parts.append(text)

        # Extract paragraph formatting
        pfmt = para.paragraph_format
        alignment = str(pfmt.alignment) if pfmt.alignment else None
        line_spacing = pfmt.line_spacing if pfmt.line_spacing else None
        indent_first = pfmt.first_line_indent.pt if pfmt.first_line_indent else None

        # Extract run formatting (first run only)
        font_name = None
        font_size = None
        is_bold = False
        is_italic = False

        if para.runs:
            run = para.runs[0]
            font = run.font
            font_name = font.name if font.name else None
            if font.size:
                font_size = font.size.pt
            is_bold = font.bold if font.bold else False
            is_italic = font.italic if font.italic else False

        paragraphs.append(Paragraph(
            index=i,
            text=text,  # Keep full text
            style_name=para.style.name if para.style else None,
            font_name=font_name,
            font_size=font_size,
            is_bold=is_bold,
            is_italic=is_italic,
            alignment=alignment,
            line_spacing=line_spacing,
            indent_first_line=indent_first
        ))

    # Extract page layout
    if doc.sections:
        section = doc.sections[0]
        orientation = "portrait" if section.orientation == 0 else "landscape"

        # Determine paper type
        width_pt = section.page_width.pt if section.page_width else 0
        height_pt = section.page_height.pt if section.page_height else 0

        paper_type = None
        if 11800 < width_pt < 12000 and 16500 < height_pt < 17000:
            paper_type = "A4"
        elif width_pt > height_pt:
            paper_type = "Landscape"

        # Margins
        margins = {
            "top": section.top_margin.pt if section.top_margin else 0,
            "bottom": section.bottom_margin.pt if section.bottom_margin else 0,
            "left": section.left_margin.pt if section.left_margin else 0,
            "right": section.right_margin.pt if section.right_margin else 0,
        }

        page_layout = PageLayout(
            orientation=orientation,
            paper_type=paper_type,
            margins=margins
        )
    else:
        page_layout = PageLayout()

    # Metadata
    core_props = doc.core_properties

    # Count all text including tables and body paragraphs
    all_text = content_parts.copy()
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    if para.text.strip():
                        all_text.append(para.text.strip())

    full_content = "\n".join(all_text)
    # For Chinese text, count characters; for English, count words
    if any('\u4e00' <= c <= '\u9fff' for c in full_content):
        word_count = len(full_content)  # Chinese: count characters
    else:
        word_count = sum(len(t.split()) for t in all_text)  # English: count words

    metadata = DocumentMetadata(
        title=core_props.title if core_props.title else None,
        author=core_props.author if core_props.author else None,
        page_count=len(doc.sections),
        word_count=word_count
    )

    return ParsedDocument(
        content="\n".join(content_parts),
        paragraphs=paragraphs,
        metadata=metadata,
        page_layout=page_layout
    )


def parse_pdf_content(file_bytes: bytes) -> ParsedDocument:
    """Parse PDF document and extract basic formatting information."""
    doc = fitz.open(stream=file_bytes, filetype="pdf")

    paragraphs = []
    content_parts = []

    for page_num, page in enumerate(doc):
        text = page.get_text().strip()
        if not text:
            continue

        lines = text.split("\n")
        for i, line in enumerate(lines):
            if line.strip():
                content_parts.append(line.strip())
                paragraphs.append(Paragraph(
                    index=len(paragraphs),
                    text=line.strip(),  # Keep full text
                    style_name=None,
                    font_name=None,
                    font_size=None,
                    is_bold=False,
                    is_italic=False,
                    alignment=None,
                    line_spacing=None,
                    indent_first_line=None
                ))

    # Page layout from first page
    if doc:
        page = doc[0]
        rect = page.rect
        paper_type = "A4" if abs(rect.width - 595) < 50 and abs(rect.height - 842) < 50 else "Custom"

        page_layout = PageLayout(
            orientation="landscape" if rect.width > rect.height else "portrait",
            paper_type=paper_type,
            margins={
                "top": page.margins.top,
                "bottom": page.margins.bottom,
                "left": page.margins.left,
                "right": page.margins.right
            }
        )
    else:
        page_layout = PageLayout()

    metadata = DocumentMetadata(
        page_count=len(doc),
        word_count=sum(len(p.text.split()) for p in paragraphs)
    )

    return ParsedDocument(
        content="\n".join(content_parts),
        paragraphs=paragraphs,
        metadata=metadata,
        page_layout=page_layout
    )


def check_format(doc: ParsedDocument, requirements: FormatRequirement) -> FormatCheckResult:
    """Check document format against requirements."""
    issues = []

    # Check paragraphs
    for para in doc.paragraphs:
        issue_type = None
        expected = None
        actual = None
        severity = "minor"

        # Check font size
        if requirements.font_size_body and para.font_size:
            if abs(para.font_size - requirements.font_size_body) > 0.5:
                issue_type = "font_size"
                expected = f"{requirements.font_size_body}pt"
                actual = f"{para.font_size}pt"
                severity = "major"

        # Check line spacing
        if requirements.line_spacing and para.line_spacing:
            if abs(para.line_spacing - requirements.line_spacing) > 0.1:
                issue_type = "line_spacing"
                expected = f"{requirements.line_spacing}x"
                actual = f"{para.line_spacing}x"
                severity = "minor"

        # Check alignment
        if para.alignment and str(para.alignment).lower() != "justify":
            issue_type = "alignment"
            expected = "justify"
            actual = str(para.alignment)
            severity = "minor"

        if issue_type:
            issues.append(FormatIssue(
                paragraph_index=para.index,
                content_preview=para.text[:50],
                issue_type=issue_type,
                expected=expected,
                actual=actual,
                severity=severity,
                suggestion=f"将{issue_type}改为{expected}"
            ))

    # Count severity
    critical = sum(1 for i in issues if i.severity == "critical")
    major = sum(1 for i in issues if i.severity == "major")
    minor = len(issues) - critical - major

    return FormatCheckResult(
        total_issues=len(issues),
        critical_count=critical,
        major_count=major,
        minor_count=minor,
        issues=issues[:50]  # Limit to first 50 issues
    )


# ==================== API Endpoints ====================

@app.get("/")
async def root():
    return {"message": "Paper Format Checker API", "version": "1.0.0"}


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.post("/parse/docx", response_model=ParsedDocument)
async def parse_docx(file: UploadFile = File(...)):
    """Parse a Word document and extract formatting information."""
    if not file.filename.endswith(".docx"):
        raise HTTPException(status_code=400, detail="Only .docx files are supported")

    contents = await file.read()

    try:
        result = parse_docx_content(contents)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to parse document: {str(e)}")


@app.post("/parse/pdf", response_model=ParsedDocument)
async def parse_pdf(file: UploadFile = File(...)):
    """Parse a PDF document and extract formatting information."""
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only .pdf files are supported")

    contents = await file.read()

    try:
        result = parse_pdf_content(contents)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to parse document: {str(e)}")


@app.post("/check/format", response_model=FormatCheckResult)
async def check_document_format(
    document: ParsedDocument,
    requirements: FormatRequirement
):
    """Check document format against requirements."""
    try:
        result = check_format(document, requirements)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to check format: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
