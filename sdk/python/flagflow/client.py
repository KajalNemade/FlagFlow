"""FlagFlow Python SDK — main client."""
from __future__ import annotations

import logging
import threading
from typing import Any

import httpx

from .cache import FlagCache
from .hashing import in_rollout
from .models import EvalReason, EvalResult, UserContext

logger = logging.getLogger("flagflow")


class FlagFlowClient:
    """
    Thread-safe FlagFlow client with local cache and server evaluation.

    Usage:
        client = FlagFlowClient(
            api_url="http://localhost:8000",
            workspace_slug="my-workspace",
            environment="production",
        )
        user = UserContext(user_key="user-123", plan="pro")
        if client.is_enabled("my-flag", user):
            ...
        client.close()
    """

    def __init__(
        self,
        api_url:        str = "http://localhost:8000",
        workspace_slug: str = "flagflow-demo",
        environment:    str = "production",
        cache_ttl:      int = 30,
        timeout:        float = 5.0,
        offline:        bool = False,
    ) -> None:
        self._base            = api_url.rstrip("/")
        self._workspace       = workspace_slug
        self._env             = environment
        self._offline         = offline
        self._cache           = FlagCache(ttl=cache_ttl)
        self._http            = httpx.Client(timeout=timeout)
        self._lock            = threading.RLock()

    # ── Public API ────────────────────────────────────────────────────────────

    def is_enabled(
        self,
        flag_key: str,
        user:     UserContext,
        default:  bool = False,
    ) -> bool:
        result = self._evaluate(flag_key, user, default)
        return bool(result.value)

    def get_variant(
        self,
        flag_key: str,
        user:     UserContext,
        default:  Any = None,
    ) -> Any:
        result = self._evaluate(flag_key, user, default)
        return result.value

    def track(
        self,
        event_name:  str,
        user:        UserContext,
        properties:  dict[str, Any] | None = None,
    ) -> None:
        if self._offline:
            return
        try:
            self._http.post(
                f"{self._base}/api/v1/analytics/track",
                json={
                    "event": event_name,
                    "user_key": user.user_key,
                    "properties": properties or {},
                },
            )
        except Exception as exc:
            logger.debug("track failed: %s", exc)

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> "FlagFlowClient":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()

    # ── Internal ──────────────────────────────────────────────────────────────

    def _evaluate(self, flag_key: str, user: UserContext, default: Any) -> EvalResult:
        cache_key = f"{self._workspace}:{self._env}:{flag_key}"
        cached = self._cache.get(cache_key)
        if cached is not None:
            return EvalResult(
                value=cached["value"],
                reason=EvalReason.CACHE_HIT,
                flag_key=flag_key,
                enabled=cached.get("enabled", False),
            )

        if self._offline:
            return EvalResult(value=default, reason=EvalReason.DEFAULT, flag_key=flag_key)

        try:
            resp = self._http.post(
                f"{self._base}/api/v1/evaluate",
                json={
                    "flag_key":    flag_key,
                    "environment": self._env,
                    "context":     user.to_dict(),
                },
            )
            resp.raise_for_status()
            data = resp.json()

            self._cache.set(cache_key, {
                "value":   data["value"],
                "enabled": data.get("enabled", False),
            })

            return EvalResult(
                value    = data["value"],
                reason   = EvalReason(data.get("reason", "DEFAULT")),
                flag_key = flag_key,
                enabled  = data.get("enabled", False),
            )
        except Exception as exc:
            logger.warning("evaluate failed for %s: %s", flag_key, exc)
            return EvalResult(value=default, reason=EvalReason.ERROR, flag_key=flag_key)
