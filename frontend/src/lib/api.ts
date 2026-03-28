/**
 * API client for Paper Format Checker
 */
const API_BASE = 'http://localhost:8000';

export interface Paragraph {
  index: number;
  text: string;
  style_name?: string;
  font_name?: string;
  font_size?: number;
  is_bold: boolean;
  is_italic: boolean;
  alignment?: string;
  line_spacing?: number;
  indent_first_line?: number;
}

export interface DocumentMetadata {
  title?: string;
  author?: string;
  page_count: number;
  word_count: number;
}

export interface PageLayout {
  orientation: string;
  paper_type?: string;
  margins: Record<string, number>;
}

export interface ParsedDocument {
  content: string;
  paragraphs: Paragraph[];
  metadata: DocumentMetadata;
  page_layout: PageLayout;
}

export interface FormatRequirement {
  font_body?: string;
  font_size_body?: number;
  font_heading?: string;
  font_size_heading1?: number;
  font_size_heading2?: number;
  line_spacing?: number;
  indent_first_line?: number;
  margin_top?: number;
  margin_bottom?: number;
  margin_left?: number;
  margin_right?: number;
}

export interface FormatIssue {
  paragraph_index: number;
  content_preview: string;
  issue_type: string;
  expected: string;
  actual: string;
  severity: string;
  suggestion: string;
}

export interface FormatCheckResult {
  total_issues: number;
  critical_count: number;
  major_count: number;
  minor_count: number;
  issues: FormatIssue[];
}

export async function parseDocx(file: File): Promise<ParsedDocument> {
  const formData = new FormData();
  formData.append('file', file);

  const response = await fetch(`${API_BASE}/parse/docx`, {
    method: 'POST',
    body: formData
  });

  if (!response.ok) {
    const error = await response.text();
    throw new Error(`Failed to parse docx: ${error}`);
  }

  return response.json();
}

export async function parsePdf(file: File): Promise<ParsedDocument> {
  const formData = new FormData();
  formData.append('file', file);

  const response = await fetch(`${API_BASE}/parse/pdf`, {
    method: 'POST',
    body: formData
  });

  if (!response.ok) {
    const error = await response.text();
    throw new Error(`Failed to parse pdf: ${error}`);
  }

  return response.json();
}

export async function checkFormat(
  document: ParsedDocument,
  requirements: FormatRequirement
): Promise<FormatCheckResult> {
  const response = await fetch(`${API_BASE}/check/format`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({ document, requirements })
  });

  if (!response.ok) {
    const error = await response.text();
    throw new Error(`Failed to check format: ${error}`);
  }

  return response.json();
}
