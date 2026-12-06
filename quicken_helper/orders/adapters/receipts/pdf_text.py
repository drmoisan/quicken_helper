"""PDF receipt text extraction (rule R8).

This module holds the only ``pypdf`` import of the production code. It reads
PDF bytes from memory, never from a path, and joins the page texts with
``\\n`` using the layout-preserving extraction mode, so receipt columns keep
their order on each line. A failure is reported as ``PdfTextError`` with one
of three reason codes; no PDF byte is logged.
"""

from __future__ import annotations

import io
from typing import Literal

from pypdf import PdfReader
from pypdf.errors import PyPdfError

__all__ = ["PdfTextError", "PdfTextReason", "extract_text"]

type PdfTextReason = Literal["encrypted_pdf", "no_text_layer", "invalid_pdf"]

# A PDF file starts with this marker within its first bytes; checking it first
# keeps the library from logging the leading bytes of a file that is not a PDF.
_PDF_MARKER = b"%PDF-"
_MARKER_WINDOW = 1024


class PdfTextError(ValueError):
    """Raised when text cannot be read from PDF bytes.

    Attributes:
        reason: ``encrypted_pdf``, ``no_text_layer``, or ``invalid_pdf``.
    """

    def __init__(self, reason: PdfTextReason) -> None:
        """Create the error.

        Args:
            reason: The reason code reported to the client.
        """
        super().__init__(reason)
        self.reason: PdfTextReason = reason


def _read_pages(data: bytes) -> list[str]:
    """Return the layout-mode text of every page.

    Args:
        data: The PDF bytes.

    Returns:
        list[str]: One text per page, in page order.

    Raises:
        PdfTextError: ``encrypted_pdf`` for an encrypted file, ``invalid_pdf``
            when the library cannot parse the bytes.
    """
    try:
        reader = PdfReader(io.BytesIO(data))
        # An encrypted file is rejected before any page is read.
        if reader.is_encrypted:
            raise PdfTextError("encrypted_pdf")
        # Extract each page in order with the layout-preserving mode.
        return [page.extract_text(extraction_mode="layout") for page in reader.pages]
    except PyPdfError as error:
        raise PdfTextError("invalid_pdf") from error


def extract_text(data: bytes) -> str:
    """Return the text of a PDF with a text layer, pages joined by ``\\n``.

    Args:
        data: The PDF file bytes.

    Returns:
        str: The extracted text.

    Raises:
        PdfTextError: ``invalid_pdf`` when the bytes are not a readable PDF,
            ``encrypted_pdf`` when the file is encrypted, ``no_text_layer``
            when the extracted text is empty or whitespace only.
    """
    if _PDF_MARKER not in data[:_MARKER_WINDOW]:
        raise PdfTextError("invalid_pdf")
    text = "\n".join(_read_pages(data))
    if not text.strip():
        raise PdfTextError("no_text_layer")
    return text
