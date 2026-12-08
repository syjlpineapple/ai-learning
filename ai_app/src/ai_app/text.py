"""确定性文本清洗规则。"""

from __future__ import annotations

import re


_EXTRA_BLANK_LINES = re.compile(r"\n{3,}")


def clean_text(text: str) -> str:
    """统一换行、移除 NUL、裁掉行尾空白并限制连续空行。

    这个函数是幂等的：对同一结果再次清洗不会再改变内容。
    """
    normalized = text.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
    normalized = "\n".join(line.rstrip() for line in normalized.split("\n"))
    normalized = _EXTRA_BLANK_LINES.sub("\n\n", normalized)
    return normalized.strip()
