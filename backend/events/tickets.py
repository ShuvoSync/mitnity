import io

import segno


def qr_png(ticket_code):
    """The QR code of a ticket, as PNG bytes."""
    buffer = io.BytesIO()
    segno.make(ticket_code, error="m", micro=False).save(buffer, kind="png", scale=8)
    return buffer.getvalue()
