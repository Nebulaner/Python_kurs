"""Генерация файла для загрузки: PNG с градиентом и случайными фигурами."""

from __future__ import annotations

import io
import random

from PIL import Image, ImageDraw


def generate_png(width: int = 256, height: int = 256) -> bytes:
    img = Image.new("RGB", (width, height))
    px = img.load()
    for y in range(height):
        for x in range(width):
            px[x, y] = (x % 256, y % 256, (x + y) % 256)
    draw = ImageDraw.Draw(img)
    for _ in range(10):
        x1 = random.randint(0, width)
        y1 = random.randint(0, height)
        x2 = random.randint(0, width)
        y2 = random.randint(0, height)
        color = (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255))
        draw.rectangle(
            [min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)],
            outline=color,
            width=3,
        )
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()