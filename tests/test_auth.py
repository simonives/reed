# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Simon Ives and contributors

from __future__ import annotations

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from reed.api.deps import require_api_key
from reed.config import Settings, get_settings
from reed.mcp_server import ApiKeyMiddleware


class TestAuthSettings:
    def test_allow_insecure_no_auth_defaults_false(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("REED_ALLOW_INSECURE_NO_AUTH", raising=False)
        assert Settings().allow_insecure_no_auth is False

    def test_allow_insecure_no_auth_env_override(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("REED_ALLOW_INSECURE_NO_AUTH", "true")
        assert Settings().allow_insecure_no_auth is True


class TestFailClosedLifespan:
    @pytest.mark.parametrize("raw_key", ["", "   ", "\t\n"])
    def test_startup_fails_closed_when_api_key_unset_or_blank(
        self, tmp_path, monkeypatch: pytest.MonkeyPatch, raw_key: str
    ) -> None:
        monkeypatch.setenv("REED_API_KEY", raw_key)
        monkeypatch.delenv("REED_ALLOW_INSECURE_NO_AUTH", raising=False)
        monkeypatch.setenv("REED_DATA_PATH", str(tmp_path / "test.kuzu"))
        monkeypatch.setenv("REED_FRONTEND_PATH", "/nonexistent")
        get_settings.cache_clear()

        from reed.main import create_app

        app = create_app()
        with pytest.raises(RuntimeError, match="REED_API_KEY"), TestClient(app):
            pass

    def test_startup_allows_no_auth_only_with_explicit_opt_in(
        self, tmp_path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("REED_API_KEY", "")
        monkeypatch.setenv("REED_ALLOW_INSECURE_NO_AUTH", "true")
        monkeypatch.setenv("REED_DATA_PATH", str(tmp_path / "test.kuzu"))
        monkeypatch.setenv("REED_FRONTEND_PATH", "/nonexistent")
        get_settings.cache_clear()

        from reed.main import create_app

        app = create_app()
        with TestClient(app) as client:
            r = client.get("/api/v1/feeds")
            assert r.status_code == 200
            mcp_r = client.post(
                "/mcp",
                json={"jsonrpc": "2.0", "id": 1, "method": "ping"},
                headers={"Accept": "application/json, text/event-stream"},
            )
            assert mcp_r.status_code not in (401, 503)


class TestFailClosedRequestDefenseInDepth:
    @pytest.mark.parametrize("raw_key", ["", "   "])
    async def test_require_api_key_rejects_unset_key_when_not_opted_in(
        self, monkeypatch: pytest.MonkeyPatch, raw_key: str
    ) -> None:
        monkeypatch.setenv("REED_API_KEY", raw_key)
        monkeypatch.delenv("REED_ALLOW_INSECURE_NO_AUTH", raising=False)
        get_settings.cache_clear()

        with pytest.raises(HTTPException) as exc_info:
            await require_api_key(api_key=None)
        assert exc_info.value.status_code == 503

    async def test_require_api_key_allows_when_explicitly_opted_in(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("REED_API_KEY", "")
        monkeypatch.setenv("REED_ALLOW_INSECURE_NO_AUTH", "true")
        get_settings.cache_clear()

        await require_api_key(api_key=None)

    @pytest.mark.parametrize("raw_key", ["", "   "])
    async def test_mcp_middleware_rejects_unset_key_when_not_opted_in(
        self, monkeypatch: pytest.MonkeyPatch, raw_key: str
    ) -> None:
        monkeypatch.setenv("REED_API_KEY", raw_key)
        monkeypatch.delenv("REED_ALLOW_INSECURE_NO_AUTH", raising=False)
        get_settings.cache_clear()

        called = False

        async def inner_app(scope, receive, send):
            nonlocal called
            called = True

        sent: list[dict] = []

        async def send(msg):
            sent.append(msg)

        async def receive():
            return {"type": "http.request", "body": b""}

        mw = ApiKeyMiddleware(inner_app)
        await mw({"type": "http", "headers": []}, receive, send)
        assert not called
        assert sent[0]["status"] == 503
