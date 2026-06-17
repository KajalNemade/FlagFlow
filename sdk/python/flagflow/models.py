from __future__ import annotations
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class EvalReason(str, Enum):
    TARGETING_MATCH = "TARGETING_MATCH"
    ROLLOUT         = "ROLLOUT"
    KILL_SWITCH     = "KILL_SWITCH"
    DISABLED        = "DISABLED"
    DEFAULT         = "DEFAULT"
    CACHE_HIT       = "CACHE_HIT"
    ERROR           = "ERROR"


@dataclass(frozen=True)
class UserContext:
    user_key: str
    email:    str | None = None
    plan:     str | None = None
    country:  str | None = None
    custom:   dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {"user_key": self.user_key}
        if self.email:   d["email"]   = self.email
        if self.plan:    d["plan"]    = self.plan
        if self.country: d["country"] = self.country
        d.update(self.custom)
        return d

    def get(self, attr: str) -> Any:
        return self.to_dict().get(attr)


@dataclass
class EvalResult:
    value:    Any
    reason:   EvalReason
    flag_key: str
    enabled:  bool = False
