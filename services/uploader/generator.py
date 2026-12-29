from __future__ import annotations

import random
import string

TARGET_SIZE = 8 * 1024 * 1024

_ALPHABET = string.ascii_letters + string.digits + " "


def generate_txt(target_size: int = TARGET_SIZE) -> bytes:
    parts: list[str] = []
    total = 0
    i = 0
    while total < target_size:
        length = random.randint(20, 80)
        line = f"{i:06d}: " + "".join(random.choices(_ALPHABET, k=length)) + "\n"
        parts.append(line)
        total += len(line)
        i += 1
    return "".join(parts).encode("utf-8")