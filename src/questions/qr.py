from base64 import b64encode
from io import BytesIO

import qrcode


def make_qr_image(url):
    """Закодировать ссылку в PNG для вставки в HTML без временных файлов."""
    image = qrcode.make(url)
    with BytesIO() as buffer:
        image.save(buffer, format="PNG")
        encoded_image = b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded_image}"
