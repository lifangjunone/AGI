"""Rule configuration: defaults, validation, merging and explainability."""

from __future__ import annotations

import copy
import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from .registry import (
    REGISTRY,
    SEVERITIES,
    RuleSpec,
    ensure_rules_loaded,
)
from .yamlish import YamlError, parse_yaml

__all__ = [
    "ConfigError",
    "RuleSettings",
    "Config",
    "default_config",
    "load_config",
    "config_from_dict",
    "parse_param_value",
]

_ALLOWED_TOP_LEVEL = {"version", "description", "scoring", "rules", "ignore"}
_ALLOWED_RULE_KEYS = {"severity", "enabled", "params"}
_ALLOWED_SCORING_KEYS = {"error", "warning", "info", "budget_per_question"}


class ConfigError(ValueError):
    """Invalid or inconsistent configuration."""


@dataclass
class RuleSettings:
    spec: RuleSpec
    severity: str
    params: Dict[str, Any]

    @property
    def enabled(self) -> bool:
        return self.severity != "off"


@dataclass
class Config:
    rules: Dict[str, RuleSettings]
    weights: Dict[str, float]
    budget_per_question: float
    ignore: List[Dict[str, str]] = field(default_factory=list)
    source: str = "<defaults>"

    def settings(self, rule_id: str) -> RuleSettings:
        return self.rules[rule_id]

    def active_rules(self) -> List[RuleSettings]:
        return [self.rules[key] for key in sorted(self.rules) if self.rules[key].enabled]

    def is_ignored(self, rule_id: str, question_id: str) -> bool:
        for entry in self.ignore:
            if entry["rule"] == rule_id and entry["question"] in ("*", question_id):
                return True
        return False

    def with_overrides(
        self,
        disable: Sequence[str] = (),
        severity: Optional[Dict[str, str]] = None,
        params: Sequence[Tuple[str, str, Any]] = (),
        ignore: Sequence[Tuple[str, str]] = (),
        source_suffix: str = " + CLI overrides",
    ) -> "Config":
        rules = {
            key: RuleSettings(spec=value.spec, severity=value.severity, params=copy.deepcopy(value.params))
            for key, value in self.rules.items()
        }
        for rule_id in disable:
            if rule_id not in rules:
                raise ConfigError("unknown rule %r in --disable" % rule_id)
            rules[rule_id].severity = "off"
        for rule_id, level in (severity or {}).items():
            if rule_id not in rules:
                raise ConfigError("unknown rule %r in --severity" % rule_id)
            if level not in SEVERITIES and level != "off":
                raise ConfigError("invalid severity %r for %s" % (level, rule_id))
            rules[rule_id].severity = level
        for rule_id, key, value in params:
            if rule_id not in rules:
                raise ConfigError("unknown rule %r in --param" % rule_id)
            if key not in rules[rule_id].spec.params:
                raise ConfigError(
                    "unknown parameter %r for %s (available: %s)"
                    % (key, rule_id, ", ".join(sorted(rules[rule_id].spec.params)) or "none")
                )
            rules[rule_id].params[key] = _coerce_param(
                value, rules[rule_id].spec.params[key], rule_id, key
            )
        merged_ignore = [dict(entry) for entry in self.ignore]
        for rule_id, question_id in ignore:
            if rule_id not in rules:
                raise ConfigError("unknown rule %r in --ignore" % rule_id)
            merged_ignore.append({"rule": rule_id, "question": question_id or "*"})
        changed = bool(disable or severity or params or ignore)
        source = self.source + (source_suffix if changed else "")
        return Config(
            rules=rules,
            weights=dict(self.weights),
            budget_per_question=self.budget_per_question,
            ignore=merged_ignore,
            source=source,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "source": self.source,
            "scoring": {
                "error": self.weights["error"],
                "warning": self.weights["warning"],
                "info": self.weights["info"],
                "budget_per_question": self.budget_per_question,
            },
            "rules": {
                rule_id: {
                    "name": settings.spec.name,
                    "category": settings.spec.category,
                    "severity": settings.severity,
                    "enabled": settings.enabled,
                    "params": copy.deepcopy(settings.params),
                }
                for rule_id, settings in sorted(self.rules.items())
            },
            "ignore": [dict(entry) for entry in self.ignore],
        }


def _coerce_param(value: Any, default: Any, rule_id: str, key: str) -> Any:
    if isinstance(value, str) and not isinstance(default, str):
        value = parse_param_value(value, default)
    if isinstance(default, bool):
        if not isinstance(value, bool):
            raise ConfigError("%s.%s must be a boolean" % (rule_id, key))
        return value
    if isinstance(default, int) and not isinstance(default, bool):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ConfigError("%s.%s must be an integer" % (rule_id, key))
        if isinstance(value, float) and not value.is_integer():
            raise ConfigError("%s.%s must be an integer" % (rule_id, key))
        return int(value)
    if isinstance(default, float):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ConfigError("%s.%s must be a number" % (rule_id, key))
        return float(value)
    if isinstance(default, str):
        if not isinstance(value, str):
            raise ConfigError("%s.%s must be a string" % (rule_id, key))
        return value
    if isinstance(default, list):
        if not isinstance(value, list):
            raise ConfigError("%s.%s must be a list" % (rule_id, key))
        return list(value)
    return value


def parse_param_value(text: str, default: Any) -> Any:
    """Parse CLI ``--param`` values using the parameter's default type."""
    text = text.strip()
    if isinstance(default, bool):
        if text.casefold() in ("1", "true", "yes", "on"):
            return True
        if text.casefold() in ("0", "false", "no", "off"):
            return False
        raise ConfigError("expected true/false, got %r" % text)
    if isinstance(default, int) and not isinstance(default, bool):
        try:
            return int(text)
        except ValueError as exc:
            raise ConfigError("expected an integer, got %r" % text) from exc
    if isinstance(default, float):
        try:
            return float(text)
        except ValueError as exc:
            raise ConfigError("expected a number, got %r" % text) from exc
    if isinstance(default, list):
        return [part.strip() for part in text.split(",") if part.strip()]
    return text


def _validate_severity(rule_id: str, level: Any) -> str:
    if level == "off":
        return "off"
    if not isinstance(level, str) or level not in SEVERITIES:
        raise ConfigError(
            "%s: severity must be one of %s or 'off', got %r"
            % (rule_id, ", ".join(SEVERITIES), level)
        )
    return level


def _apply_rule_section(config: Config, section: Any) -> None:
    if not isinstance(section, dict):
        raise ConfigError("'rules' must be an object mapping rule ids to settings")
    for rule_id, raw in section.items():
        if rule_id not in config.rules:
            hint = ""
            candidates = [key for key in config.rules if key.lower() == str(rule_id).lower()]
            if candidates:
                hint = " Did you mean %s?" % candidates[0]
            raise ConfigError("unknown rule id %r%s" % (rule_id, hint))
        if not isinstance(raw, dict):
            raise ConfigError("%s: settings must be an object" % rule_id)
        unknown = set(raw) - _ALLOWED_RULE_KEYS
        if unknown:
            raise ConfigError(
                "%s: unknown setting(s) %s (allowed: severity, enabled, params)"
                % (rule_id, ", ".join(sorted(unknown)))
            )
        settings = config.rules[rule_id]
        if "severity" in raw:
            settings.severity = _validate_severity(rule_id, raw["severity"])
        if "enabled" in raw:
            if not isinstance(raw["enabled"], bool):
                raise ConfigError("%s: 'enabled' must be a boolean" % rule_id)
            if not raw["enabled"]:
                settings.severity = "off"
            elif settings.severity == "off":
                settings.severity = settings.spec.default_severity
        if "params" in raw:
            params = raw["params"]
            if not isinstance(params, dict):
                raise ConfigError("%s: 'params' must be an object" % rule_id)
            unknown_params = set(params) - set(settings.spec.params)
            if unknown_params:
                raise ConfigError(
                    "%s: unknown parameter(s) %s (available: %s)"
                    % (rule_id, ", ".join(sorted(unknown_params)), ", ".join(sorted(settings.spec.params)) or "none")
                )
            for key, value in params.items():
                settings.params[key] = _coerce_param(value, settings.spec.params[key], rule_id, key)


def _apply_scoring_section(config: Config, section: Any) -> None:
    if not isinstance(section, dict):
        raise ConfigError("'scoring' must be an object")
    unknown = set(section) - _ALLOWED_SCORING_KEYS
    if unknown:
        raise ConfigError("unknown scoring key(s): %s" % ", ".join(sorted(unknown)))
    for key in SEVERITIES:
        if key in section:
            value = section[key]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
                raise ConfigError("scoring.%s must be a non-negative number" % key)
            config.weights[key] = float(value)
    if "budget_per_question" in section:
        value = section["budget_per_question"]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            raise ConfigError("scoring.budget_per_question must be a positive number")
        config.budget_per_question = float(value)


def _apply_ignore_section(config: Config, section: Any) -> None:
    if not isinstance(section, list):
        raise ConfigError("'ignore' must be a list of {rule, question} objects")
    for index, entry in enumerate(section):
        if isinstance(entry, str):
            parts = entry.split(":", 1)
            rule_id, question_id = parts[0], (parts[1] if len(parts) > 1 else "*")
        elif isinstance(entry, dict):
            unknown = set(entry) - {"rule", "question"}
            if unknown:
                raise ConfigError("ignore[%d]: unknown key(s) %s" % (index, ", ".join(sorted(unknown))))
            rule_id = entry.get("rule")
            question_id = entry.get("question", "*")
        else:
            raise ConfigError("ignore[%d] must be an object or 'RULE:QUESTION'" % index)
        if not isinstance(rule_id, str) or rule_id not in config.rules:
            raise ConfigError("ignore[%d]: unknown rule id %r" % (index, rule_id))
        if question_id is None:
            question_id = "*"
        if not isinstance(question_id, str):
            raise ConfigError("ignore[%d]: 'question' must be a string" % index)
        config.ignore.append({"rule": rule_id, "question": question_id})


def default_config() -> Config:
    ensure_rules_loaded()
    rules = {
        rule_id: RuleSettings(spec=spec, severity=spec.default_severity, params=copy.deepcopy(spec.params))
        for rule_id, spec in REGISTRY.items()
    }
    return Config(
        rules=rules,
        weights={"error": 12.0, "warning": 5.0, "info": 1.5},
        budget_per_question=40.0,
        ignore=[],
        source="<defaults>",
    )


def config_from_dict(data: Any, source: str = "<memory>") -> Config:
    if not isinstance(data, dict):
        raise ConfigError("configuration must be a JSON/YAML object")
    unknown = set(data) - _ALLOWED_TOP_LEVEL
    if unknown:
        raise ConfigError("unknown top-level key(s): %s" % ", ".join(sorted(unknown)))
    config = default_config()
    config.source = source
    if "description" in data and not isinstance(data["description"], str):
        raise ConfigError("'description' must be a string")
    if "version" in data and data["version"] not in (1, "1"):
        raise ConfigError("unsupported config version %r (expected 1)" % data["version"])
    if "rules" in data:
        _apply_rule_section(config, data["rules"])
    if "scoring" in data:
        _apply_scoring_section(config, data["scoring"])
    if "ignore" in data:
        _apply_ignore_section(config, data["ignore"])
    return config


def load_config(path: str) -> Config:
    if not os.path.exists(path):
        raise ConfigError("config file not found: %s" % path)
    try:
        text = Path(path).read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise ConfigError("cannot read config: %s" % exc) from exc
    if not text.strip():
        raise ConfigError("config file is empty: %s" % path)
    stripped = text.lstrip()
    try:
        if path.endswith((".yaml", ".yml")):
            data = parse_yaml(text)
        elif path.endswith(".json") or stripped.startswith(("{", "[")):
            data = json.loads(text)
        else:
            data = parse_yaml(text)
    except (json.JSONDecodeError, YamlError) as exc:
        raise ConfigError("cannot parse config %s: %s" % (path, exc)) from exc
    return config_from_dict(data, source=path)
