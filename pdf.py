"""Structured, dependency-free invoice PDF export."""

from __future__ import annotations

import re
import struct
import zlib
from pathlib import Path

from app_paths import assets_dir
from invoice import Invoice


def _escape(value: str, limit: int = 90) -> str:
    value = re.sub(r"[\r\n]+", " ", value)[:limit]
    return value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _text(x: int, y: int, value: str, size: int = 9, bold: bool = False) -> str:
    font = "/F2" if bold else "/F1"
    return f"BT {font} {size} Tf 0 0 0 rg {x} {y} Td ({_escape(value)}) Tj ET"


def _png_data(path: Path) -> tuple[int, int, bytes] | None:
    if not path.is_file():
        return None
    data = path.read_bytes()
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return None
    width, height = struct.unpack(">II", data[16:24])
    position, compressed = 8, bytearray()
    while position < len(data):
        length = struct.unpack(">I", data[position:position + 4])[0]
        chunk = data[position + 4:position + 8]
        payload = data[position + 8:position + 8 + length]
        position += length + 12
        if chunk == b"IDAT":
            compressed.extend(payload)
    raw = zlib.decompress(bytes(compressed))
    row_size = width * 3
    pixels = b"".join(
        raw[offset + 1:offset + 1 + row_size]
        for offset in range(0, len(raw), row_size + 1)
    )
    return width, height, pixels


def write_invoice_pdf(invoice: Invoice, path: Path, company=None, customer=None) -> None:
    logo = _png_data(assets_dir() / "company_logo_placeholder.png")
    company_name = getattr(company, "name", "[Company name]")
    company_address = getattr(company, "address", "") or getattr(company, "city", "")
    company_id = getattr(company, "id_number", "[ID]")
    company_vat = getattr(company, "vat_number", "[VAT]")
    company_contact = getattr(company, "contact", "")
    customer_address = getattr(customer, "address", "[Customer address]")
    customer_id = getattr(customer, "pib", "") or getattr(customer, "jib", "") or "[customer ID]"
    commands = [
        "q", "0.05 0.65 0.88 rg", "50 705 495 32 re", "f", "Q",
        _text(62, 716, "INVOICE", 16, True).replace("0 0 0 rg", "1 1 1 rg"),
    ]
    if logo:
        commands.extend(["q", "150 0 0 38 50 750 cm", "/Im1 Do", "Q"])
    commands.extend([
        _text(220, 770, company_name, 11, True),
        _text(220, 754, company_address),
        _text(220, 740, f"ID: {company_id}   VAT: {company_vat}"),
        _text(220, 726, company_contact),
        _text(390, 770, f"Issue date: {invoice.issued_on.isoformat()}"),
        _text(390, 754, f"Due date: {invoice.due_on.isoformat()}"),
        _text(390, 738, f"Invoice no.: {invoice.invoice_number or '[number]'}"),
        "q", "0.05 0.65 0.88 rg", "50 650 495 24 re", "f", "Q",
        _text(62, 658, "CUSTOMER", 10, True).replace("0 0 0 rg", "1 1 1 rg"),
        _text(62, 630, invoice.customer, 10, True),
        _text(62, 614, customer_address),
        _text(62, 598, f"ID/VAT: {customer_id}"),
        "q", "0.05 0.65 0.88 rg", "50 550 495 24 re", "f", "Q",
    ])
    # Redraw table headings over the blue header after filling it.
    commands.extend([
        _text(62, 558, "DESCRIPTION", 9, True).replace("0 0 0 rg", "1 1 1 rg"),
        _text(300, 558, "QTY", 9, True).replace("0 0 0 rg", "1 1 1 rg"),
        _text(355, 558, "UNIT PRICE", 9, True).replace("0 0 0 rg", "1 1 1 rg"),
        _text(445, 558, "TOTAL", 9, True).replace("0 0 0 rg", "1 1 1 rg"),
        _text(505, 558, "VAT", 9, True).replace("0 0 0 rg", "1 1 1 rg"),
        "0.75 0.85 0.9 RG", "50 550 m 50 330 l S", "295 550 m 295 330 l S",
        "350 550 m 350 330 l S", "440 550 m 440 330 l S",
        "500 550 m 500 330 l S", "545 550 m 545 330 l S",
    ])
    y = 535
    for item in invoice.items:
        vat_amount = item.total * invoice.vat_rate / 100
        commands.extend([
            _text(62, y, item.description, 9),
            _text(300, y, str(item.quantity), 9),
            _text(355, y, f"{item.unit_price:.2f}", 9),
            _text(445, y, f"{item.total:.2f}", 9),
            _text(505, y, f"{vat_amount:.2f}", 9),
            "0.75 0.85 0.9 RG", f"50 {y - 7} m 545 {y - 7} l S",
        ])
        y -= 22
    commands.extend([
        "0.75 0.85 0.9 RG", f"50 330 m 545 330 l S",
        _text(365, 285, f"SUBTOTAL: {invoice.subtotal:.2f} {invoice.currency}", 10),
        _text(365, 265, f"VAT ({invoice.vat_rate:g}%): {invoice.vat:.2f} {invoice.currency}", 10),
        _text(365, 238, f"TOTAL TO PAY: {invoice.total:.2f} {invoice.currency}", 12, True),
        _text(50, 170, f"Remarks: {invoice.remarks}", 9),
        _text(50, 125, "[Operator / issuer]"),
        _text(50, 109, "Payment method: bank transfer"),
        _text(50, 93, "Reference: [reference]"),
    ])
    content = "\n".join(commands).encode("latin-1", errors="replace")

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
        b"/Resources << /Font << /F1 5 0 R /F2 6 0 R >> "
        b"/XObject << /Im1 7 0 R >> >> /Contents 4 0 R >>",
        b"<< /Length " + str(len(content)).encode("ascii") + b" >>\nstream\n"
        + content + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>",
    ]
    if logo:
        width, height, pixels = logo
        objects.append(
            b"<< /Type /XObject /Subtype /Image /Width " + str(width).encode("ascii")
            + b" /Height " + str(height).encode("ascii")
            + b" /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /FlateDecode "
            + b"/Length " + str(len(zlib.compress(pixels))).encode("ascii") + b" >>\nstream\n"
            + zlib.compress(pixels) + b"\nendstream"
        )
    else:
        objects.append(b"<< /Type /XObject /Subtype /Image /Width 1 /Height 1 "
                       b"/ColorSpace /DeviceRGB /BitsPerComponent 8 /Length 3 >>\n"
                       b"stream\n\xff\xff\xff\nendstream")

    output = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for number, obj in enumerate(objects, 1):
        offsets.append(len(output))
        output.extend(f"{number} 0 obj\n".encode("ascii"))
        output.extend(obj)
        output.extend(b"\nendobj\n")
    xref = len(output)
    output.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    output.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        output.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    output.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref}\n%%EOF\n".encode("ascii")
    )
    path.write_bytes(output)
