from __future__ import annotations

from ai_app.manifest import IndexManifest, SourceEntry
from ai_app.policy import PolicyResolver


def test_manifest_persists_and_rejects_incompatible_configuration(tmp_path) -> None:
    manifest = IndexManifest.empty({"mode": "markdown", "dimension": 64}).with_sources(
        {"notes.md": SourceEntry("hash", "doc", ("chunk",))}
    )
    manifest.save(tmp_path)

    loaded = IndexManifest.load(tmp_path)

    assert loaded == manifest
    assert loaded is not None
    try:
        loaded.validate_config({"mode": "fixed", "dimension": 64})
    except ValueError as error:
        assert "不兼容" in str(error)
    else:
        raise AssertionError("应拒绝不兼容配置")


def test_policy_derives_current_ids_and_denies_unknown_principal() -> None:
    manifest = IndexManifest.empty({}).with_sources(
        {"allowed.md": SourceEntry("hash-a", "current-doc", ("chunk",)), "other.md": SourceEntry("hash-b", "other-doc", ("other",))}
    )
    policy = PolicyResolver({"reader": ("allowed.md",), "empty": ()})

    assert policy.allowed_document_ids("reader", manifest) == {"current-doc"}
    assert policy.allowed_document_ids("empty", manifest) == set()
    assert policy.allowed_document_ids("unknown", manifest) == set()
