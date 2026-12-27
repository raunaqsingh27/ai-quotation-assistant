from io import BytesIO

import pypdfium2
import pytest
from openpyxl import Workbook

from quotation.ingest import read_document


def test_excel_rows_become_lines():
    book, out = Workbook(), BytesIO()
    book.active.append(["Role", "Qty", "vCPU"])
    book.active.append(["app", 2, 8])
    book.save(out)
    assert "app | 2 | 8" in read_document("req.xlsx", out.getvalue())


def test_blank_pdf_is_rejected():
    pdf, out = pypdfium2.PdfDocument.new(), BytesIO()
    pdf.new_page(595, 842)
    pdf.save(out)
    with pytest.raises(ValueError, match="Scanned"):
        read_document("scan.pdf", out.getvalue())


def test_unsupported_type():
    with pytest.raises(ValueError):
        read_document("req.docx", b"x")
