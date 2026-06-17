"""FlagFlow SDK unit tests — no network required."""
import pytest
from unittest.mock import MagicMock, patch
from flagflow import FlagFlowClient, UserContext
from flagflow.models import EvalReason
from flagflow.hashing import bucket, in_rollout


class TestHashing:
    def test_deterministic(self):
        assert bucket("flag", "user-1") == bucket("flag", "user-1")

    def test_in_range(self):
        for i in range(500):
            b = bucket("my-flag", f"user-{i}")
            assert 0 <= b < 10_000

    def test_different_flags_different_buckets(self):
        b1 = bucket("flag-a", "user-x")
        b2 = bucket("flag-b", "user-x")
        assert b1 != b2

    def test_100_pct_always_in(self):
        for i in range(100):
            assert in_rollout("flag", f"user-{i}", pct=100)

    def test_0_pct_never_in(self):
        for i in range(100):
            assert not in_rollout("flag", f"user-{i}", pct=0)

    def test_consistent_assignment(self):
        user = "user-42"
        first = in_rollout("test-flag", user, pct=50)
        for _ in range(20):
            assert in_rollout("test-flag", user, pct=50) == first


class TestUserContext:
    def test_to_dict_basic(self):
        ctx = UserContext(user_key="u1")
        d = ctx.to_dict()
        assert d["user_key"] == "u1"

    def test_to_dict_full(self):
        ctx = UserContext(user_key="u1", email="a@b.com", plan="pro", country="IN",
                         custom={"beta": True})
        d = ctx.to_dict()
        assert d["email"] == "a@b.com"
        assert d["plan"] == "pro"
        assert d["beta"] is True

    def test_get_attribute(self):
        ctx = UserContext(user_key="u1", plan="enterprise", custom={"region": "EU"})
        assert ctx.get("plan") == "enterprise"
        assert ctx.get("region") == "EU"
        assert ctx.get("missing") is None


class TestFlagCache:
    def test_miss_on_empty(self):
        from flagflow.cache import FlagCache
        cache = FlagCache(ttl=10)
        assert cache.get("missing") is None

    def test_set_and_get(self):
        from flagflow.cache import FlagCache
        cache = FlagCache(ttl=10)
        cache.set("key", {"value": True})
        assert cache.get("key") == {"value": True}

    def test_delete(self):
        from flagflow.cache import FlagCache
        cache = FlagCache(ttl=10)
        cache.set("key", 1)
        cache.delete("key")
        assert cache.get("key") is None

    def test_clear(self):
        from flagflow.cache import FlagCache
        cache = FlagCache(ttl=10)
        cache.set("a", 1)
        cache.set("b", 2)
        cache.clear()
        assert cache.get("a") is None
        assert cache.get("b") is None


class TestFlagFlowClientOffline:
    def test_offline_returns_default(self):
        client = FlagFlowClient(offline=True)
        user = UserContext(user_key="u1")
        assert client.is_enabled("any-flag", user) is False
        assert client.is_enabled("any-flag", user, default=True) is True

    def test_offline_get_variant_default(self):
        client = FlagFlowClient(offline=True)
        user = UserContext(user_key="u1")
        assert client.get_variant("flag", user, default="control") == "control"

    def test_offline_track_no_error(self):
        client = FlagFlowClient(offline=True)
        user = UserContext(user_key="u1")
        client.track("event", user)  # should not raise

    def test_context_manager(self):
        with FlagFlowClient(offline=True) as client:
            user = UserContext(user_key="u")
            assert client.is_enabled("flag", user) is False

    def test_cache_hit_on_second_call(self):
        """After successful API call, second call hits cache."""
        client = FlagFlowClient(offline=True)
        client._cache.set("flagflow-demo:production:my-flag", {"value": True, "enabled": True})
        user = UserContext(user_key="u1")
        result = client._evaluate("my-flag", user, default=False)
        assert result.reason == EvalReason.CACHE_HIT
        assert result.value is True


class TestFlagFlowClientMocked:
    def _make_client(self, response_data: dict) -> FlagFlowClient:
        client = FlagFlowClient(api_url="http://test", workspace_slug="ws", environment="dev")
        mock_resp = MagicMock()
        mock_resp.json.return_value = response_data
        mock_resp.raise_for_status = MagicMock()
        client._http.post = MagicMock(return_value=mock_resp)
        return client

    def test_enabled_flag(self):
        client = self._make_client({"value": True, "enabled": True, "reason": "ROLLOUT"})
        user = UserContext(user_key="u1")
        assert client.is_enabled("flag", user) is True

    def test_disabled_flag(self):
        client = self._make_client({"value": False, "enabled": False, "reason": "DISABLED"})
        user = UserContext(user_key="u1")
        assert client.is_enabled("flag", user) is False

    def test_reason_propagated(self):
        client = self._make_client({"value": True, "enabled": True, "reason": "TARGETING_MATCH"})
        user = UserContext(user_key="u1")
        result = client._evaluate("flag", user, default=False)
        assert result.reason == EvalReason.TARGETING_MATCH

    def test_network_error_returns_default(self):
        client = FlagFlowClient(api_url="http://test")
        client._http.post = MagicMock(side_effect=Exception("network down"))
        user = UserContext(user_key="u1")
        # On error the client returns the caller-provided default each time
        assert client.is_enabled("flag", user, default=False) is False
        assert client.is_enabled("flag", user, default=True) is True

    def test_get_variant_string(self):
        client = self._make_client({"value": "treatment-b", "enabled": True, "reason": "ROLLOUT"})
        user = UserContext(user_key="u1")
        assert client.get_variant("price-test", user, default="control") == "treatment-b"
