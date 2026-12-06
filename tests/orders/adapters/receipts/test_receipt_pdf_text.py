"""Tests of PDF receipt text extraction (rule R8); PDFs are built in memory."""

from __future__ import annotations

import io

import pytest
from pypdf import PdfWriter
from pypdf.generic import (
    ArrayObject,
    DecodedStreamObject,
    DictionaryObject,
    NameObject,
)

from quicken_helper.orders.adapters.receipts.pdf_text import PdfTextError, extract_text


def _escape(text: str) -> str:
    """Escape the characters that end or quote a PDF literal string."""
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_pdf(pages: list[list[str]], *, encrypt_with: str | None = None) -> bytes:
    """Return PDF bytes with one text line per entry, using a standard font.

    Args:
        pages: The lines of each page; an empty list gives a page without text.
        encrypt_with: Encrypts the file with this user password when given.

    Returns:
        bytes: The PDF file.
    """
    writer = PdfWriter()
    # Draw each page's lines top-down with the built-in Helvetica font.
    for lines in pages:
        page = writer.add_blank_page(width=300, height=400)
        if not lines:
            continue
        font = DictionaryObject(
            {
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
            }
        )
        page[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})}
        )
        commands = ["BT", "/F1 10 Tf", "14 TL", "20 380 Td"]
        # Emit one show-text operator per line, moving to the next line after each.
        for line in lines:
            commands.append(f"({_escape(line)}) Tj T*")
        commands.append("ET")
        stream = DecodedStreamObject()
        stream.set_data("\n".join(commands).encode("latin-1"))
        page.replace_contents(ArrayObject([stream]))
    if encrypt_with is not None:
        writer.encrypt(encrypt_with)
    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def test_extract_text_joins_pages_with_newline() -> None:
    """Page texts are joined with a newline in page order."""
    # Arrange
    data = build_pdf([["EXAMPLE MARKET"], ["TOTAL 6.35"]])

    # Act
    text = extract_text(data)

    # Assert
    assert [line.strip() for line in text.split("\n") if line.strip()] == [
        "EXAMPLE MARKET",
        "TOTAL 6.35",
    ]
    assert text.index("EXAMPLE MARKET") < text.index("TOTAL 6.35")


def test_encrypted_pdf_raises_reason() -> None:
    """An encrypted file fails with reason ``encrypted_pdf``."""
    # Arrange
    data = build_pdf([["EXAMPLE MARKET"]], encrypt_with="synthetic-password")

    # Act / Assert
    with pytest.raises(PdfTextError) as caught:
        extract_text(data)
    assert caught.value.reason == "encrypted_pdf"


def test_pdf_without_text_layer_raises_reason() -> None:
    """A file whose text is empty fails with reason ``no_text_layer``."""
    # Arrange
    data = build_pdf([[], []])

    # Act / Assert
    with pytest.raises(PdfTextError) as caught:
        extract_text(data)
    assert caught.value.reason == "no_text_layer"


@pytest.mark.parametrize(
    "data", [b"not a pdf", b"", b"%PDF-1.7\nsynthetic broken body"]
)
def test_non_pdf_bytes_raise_invalid_pdf(data: bytes) -> None:
    """Bytes that are not a readable PDF fail with reason ``invalid_pdf``."""
    # Arrange / Act / Assert
    with pytest.raises(PdfTextError) as caught:
        extract_text(data)
    assert caught.value.reason == "invalid_pdf"
