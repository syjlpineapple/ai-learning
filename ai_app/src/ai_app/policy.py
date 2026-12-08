"""静态主体到源文件白名单的最小权限策略。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Mapping

from ai_app.manifest import IndexManifest


class PolicyResolver:
    """从公开 JSON 策略解析主体允许访问的当前 document_id。"""

    def __init__(self, principals: Mapping[str, tuple[str, ...]]) -> None:
        self._principals = {name: frozenset(sources) for name, sources in principals.items()}

    @classmethod
    def load(cls, path: str | Path) -> "PolicyResolver":
        policy_path = Path(path)
        try:
            data = json.loads(policy_path.read_text(encoding="utf-8"))
            raw = data["principals"]
            if not isinstance(raw, dict):
                raise ValueError
            principals = {
                str(name): tuple(str(source) for source in sources)
                for name, sources in raw.items()
                if isinstance(sources, list)
            }
        except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
            raise ValueError(f"无法读取权限策略：{policy_path}。") from error
        return cls(principals)

    def allowed_document_ids(self, principal: str, manifest: IndexManifest) -> frozenset[str]:
        """未知主体、空授权均返回空集合，调用方应拒绝而非放宽检索。"""
        source_keys = self._principals.get(principal, frozenset())
        return frozenset(
            entry.document_id for source, entry in manifest.sources.items() if source in source_keys
        )
