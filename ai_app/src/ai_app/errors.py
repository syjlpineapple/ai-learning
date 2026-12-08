"""离线知识库底座的可行动错误。"""

from __future__ import annotations

from pathlib import Path


class DocumentReadError(ValueError):
    """文档不能按当前离线文本规范读入时抛出。"""


def unsupported_type_message(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        return (
            f"不支持读取 PDF：{path.name}。当前底座只支持 UTF-8 或 UTF-8 BOM 编码的 "
            "TXT、Markdown 文件；请先导出为 UTF-8 文本后重试。"
        )
    suffix = path.suffix or "无扩展名"
    return (
        f"不支持的文档类型：{suffix}。当前底座只支持 UTF-8 或 UTF-8 BOM 编码的 "
        "TXT、Markdown 文件。"
    )
