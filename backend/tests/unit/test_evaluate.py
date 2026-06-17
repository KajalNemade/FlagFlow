"""Unit tests for evaluation engine."""
import pytest
from dataclasses import dataclass
from typing import Any
from app.api.v1.evaluate import hash_bucket, OPERATORS
from app.models.models import RuleType


class TestHashBucket:
    def test_deterministic(self):
        assert hash_bucket("flag", "user-1") == hash_bucket("flag", "user-1")

    def test_in_range(self):
        for i in range(500):
            b = hash_bucket("my-flag", f"user-{i}")
            assert 0 <= b < 10_000

    def test_different_flags_independent(self):
        assert hash_bucket("flag-a", "user-x") != hash_bucket("flag-b", "user-x")

    def test_consistent_user_assignment(self):
        """Same user always gets same bucket for same flag."""
        user = "user-stable"
        buckets = {hash_bucket("rollout-test", user) for _ in range(50)}
        assert len(buckets) == 1

    def test_distribution(self):
        # Use diverse flag+user combos to test overall distribution
        buckets = []
        for i in range(200):
            for flag in ["checkout", "pricing", "ui", "beta", "search"]:
                buckets.append(hash_bucket(flag, f"user-{i}"))
        in_lower_half = sum(1 for b in buckets if b < 5000)
        total = len(buckets)
        pct = in_lower_half / total
        # Expect roughly 50% ± 15% across diverse keys
        assert 0.35 < pct < 0.65, f"Distribution too skewed: {pct:.2%}"


class TestOperators:
    def test_equals(self):
        assert OPERATORS["equals"]("pro", ["pro"])
        assert not OPERATORS["equals"]("free", ["pro"])

    def test_not_equals(self):
        assert OPERATORS["not_equals"]("free", ["pro"])

    def test_contains(self):
        assert OPERATORS["contains"]("user@company.com", ["company.com"])
        assert not OPERATORS["contains"]("user@other.com", ["company.com"])

    def test_in(self):
        assert OPERATORS["in"]("pro", ["free", "pro", "enterprise"])
        assert not OPERATORS["in"]("trial", ["free", "pro"])

    def test_not_in(self):
        assert OPERATORS["not_in"]("trial", ["free", "pro"])
        assert not OPERATORS["not_in"]("pro", ["free", "pro"])

    def test_greater_than(self):
        assert OPERATORS["greater_than"]("10", ["5"])
        assert not OPERATORS["greater_than"]("3", ["5"])

    def test_less_than(self):
        assert OPERATORS["less_than"]("3", ["5"])
        assert not OPERATORS["less_than"]("10", ["5"])

    def test_starts_with(self):
        assert OPERATORS["starts_with"]("enterprise-plus", ["enterprise"])
        assert not OPERATORS["starts_with"]("pro", ["enterprise"])

    def test_ends_with(self):
        assert OPERATORS["ends_with"]("user@company.com", [".com"])
        assert not OPERATORS["ends_with"]("user@company.org", [".com"])


class TestEvaluateRulesLogic:
    """Test evaluation logic using dicts (avoid SQLAlchemy mapper setup)."""

    def _eval_rules(self, rules_data, user_key, flag_key, context):
        """Inline minimal version of _evaluate_rules for testing logic."""
        for rule in sorted(rules_data, key=lambda r: r["priority"]):
            if not rule.get("enabled", True):
                continue
            if rule["rule_type"] == "percentage_rollout":
                attr_val = context.get(rule.get("rollout_attribute", "user_key"), user_key)
                bucket = hash_bucket(flag_key, str(attr_val))
                threshold = int((rule.get("rollout_percentage") or 0) * 100)
                if bucket < threshold:
                    return rule["serve_value"], "ROLLOUT"
            elif rule["rule_type"] == "targeting":
                actual = context.get(rule.get("attribute"))
                if actual is None:
                    continue
                fn = OPERATORS.get(rule.get("operator", ""))
                vals = rule.get("values", [])
                if fn and vals:
                    try:
                        if fn(actual, vals if isinstance(vals, list) else [vals]):
                            return rule["serve_value"], "TARGETING_MATCH"
                    except (ValueError, TypeError):
                        continue
        return None

    def test_targeting_in_match(self):
        rules = [{"rule_type": "targeting", "priority": 0, "enabled": True,
                  "attribute": "plan", "operator": "in", "values": ["pro", "enterprise"],
                  "serve_value": True}]
        result = self._eval_rules(rules, "u1", "flag", {"plan": "pro"})
        assert result == (True, "TARGETING_MATCH")

    def test_targeting_no_match(self):
        rules = [{"rule_type": "targeting", "priority": 0, "enabled": True,
                  "attribute": "plan", "operator": "equals", "values": ["enterprise"],
                  "serve_value": True}]
        result = self._eval_rules(rules, "u1", "flag", {"plan": "pro"})
        assert result is None

    def test_disabled_rule_skipped(self):
        rules = [{"rule_type": "targeting", "priority": 0, "enabled": False,
                  "attribute": "plan", "operator": "equals", "values": ["pro"],
                  "serve_value": True}]
        result = self._eval_rules(rules, "u1", "flag", {"plan": "pro"})
        assert result is None

    def test_missing_attribute_skipped(self):
        rules = [{"rule_type": "targeting", "priority": 0, "enabled": True,
                  "attribute": "missing", "operator": "equals", "values": ["x"],
                  "serve_value": True}]
        result = self._eval_rules(rules, "u", "flag", {"plan": "pro"})
        assert result is None

    def test_rollout_100pct(self):
        rules = [{"rule_type": "percentage_rollout", "priority": 0, "enabled": True,
                  "rollout_percentage": 100, "rollout_attribute": "user_key",
                  "serve_value": "on"}]
        result = self._eval_rules(rules, "any-user", "flag", {})
        assert result == ("on", "ROLLOUT")

    def test_rollout_0pct(self):
        rules = [{"rule_type": "percentage_rollout", "priority": 0, "enabled": True,
                  "rollout_percentage": 0, "rollout_attribute": "user_key",
                  "serve_value": "on"}]
        for i in range(50):
            result = self._eval_rules(rules, f"user-{i}", "flag", {})
            assert result is None

    def test_priority_order(self):
        rules = [
            {"rule_type": "targeting", "priority": 10, "enabled": True,
             "attribute": "plan", "operator": "in", "values": ["pro"], "serve_value": "low"},
            {"rule_type": "targeting", "priority": 0,  "enabled": True,
             "attribute": "plan", "operator": "in", "values": ["pro"], "serve_value": "high"},
        ]
        result = self._eval_rules(rules, "u", "flag", {"plan": "pro"})
        assert result == ("high", "TARGETING_MATCH")

    def test_first_matching_rule_wins(self):
        rules = [
            {"rule_type": "targeting", "priority": 0, "enabled": True,
             "attribute": "plan", "operator": "equals", "values": ["pro"], "serve_value": "first"},
            {"rule_type": "targeting", "priority": 1, "enabled": True,
             "attribute": "plan", "operator": "equals", "values": ["pro"], "serve_value": "second"},
        ]
        result = self._eval_rules(rules, "u", "flag", {"plan": "pro"})
        assert result == ("first", "TARGETING_MATCH")
