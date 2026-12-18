"""Command-line interface for QuizLint."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from . import __version__
from .config import Config, ConfigError, default_config, load_config, parse_param_value
from .engine import LintResult, lint_bank
from .loader import LoadError, load_bank
from .registry import SEVERITIES, list_rules
from .report.html import render_html
from .report.json_report import render_json
from .report.terminal import TerminalOptions, render_terminal

__all__ = ["main"]


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="quizlint",
        description="Deterministic quality linting for quiz banks. No LLM, no network, no dependencies.",
        epilog=(
            "examples:\n"
            "  quizlint lint examples/defective_bank.json\n"
            "  quizlint lint bank.yaml --format html -o report.html\n"
            "  quizlint lint bank.json --format json -o report.json\n"
            "  quizlint rules\n"
            "  quizlint config --config examples/quizlint.config.json\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version="QuizLint %s" % __version__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    lint = subparsers.add_parser(
        "lint",
        help="lint a JSON or YAML quiz bank",
        description="Run the rule engine and print or write a report.",
    )
    lint.add_argument("bank", help="path to a .json/.yaml/.yml bank, or - to read stdin")
    lint.add_argument(
        "-f", "--format", choices=("terminal", "json", "html"), default="terminal", help="output format (default: terminal)"
    )
    lint.add_argument("-o", "--output", help="write the report to this path instead of stdout")
    lint.add_argument("-c", "--config", help="JSON/YAML configuration file with rule and scoring overrides")
    lint.add_argument(
        "--color", choices=("auto", "always", "never"), default="auto", help="ANSI colour for terminal output (default: auto)"
    )
    lint.add_argument("--no-color", action="store_const", const="never", dest="color", help="alias for --color never")
    lint.add_argument(
        "--group-by", choices=("severity", "question"), default="severity", help="terminal grouping (default: severity)"
    )
    lint.add_argument(
        "--fail-on",
        choices=("error", "warning", "none"),
        default="error",
        help="exit 1 when findings at or above this level exist (default: error)",
    )
    lint.add_argument("--disable", action="append", metavar="RULE[,RULE]", help="disable one or more rule ids")
    lint.add_argument(
        "--severity", action="append", metavar="RULE=LEVEL", help="override severity: error, warning, info or off"
    )
    lint.add_argument(
        "--param", action="append", metavar="RULE.KEY=VALUE", help="override a rule parameter"
    )
    lint.add_argument(
        "--ignore", action="append", metavar="RULE[:QUESTION_ID]", help="suppress a rule for one question (default: all)"
    )
    lint.add_argument("--quiet", action="store_true", help="print a single summary line (terminal format only)")
    lint.add_argument("--no-evidence", action="store_true", help="hide evidence rows in terminal output")

    rules = subparsers.add_parser(
        "rules", help="list the rule catalogue", description="Show every rule, its default severity and parameters."
    )
    rules.add_argument("--json", action="store_true", help="emit the catalogue as JSON")
    rules.add_argument("--category", help="only show rules in this category")

    config = subparsers.add_parser(
        "config", help="print the resolved default configuration", description="Print the fully resolved configuration as JSON."
    )
    config.add_argument("-c", "--config", help="configuration file to resolve and print")
    return parser


def _split_list(values: Optional[Sequence[str]]) -> List[str]:
    result: List[str] = []
    for value in values or []:
        result.extend(part.strip() for part in value.split(",") if part.strip())
    return result


def _parse_severity_overrides(values: Optional[Sequence[str]]) -> Dict[str, str]:
    result: Dict[str, str] = {}
    for item in values or []:
        rule_id, separator, level = item.partition("=")
        if not separator or not rule_id.strip() or not level.strip():
            raise ConfigError("--severity expects RULE=LEVEL, got %r" % item)
        level = level.strip()
        if level not in SEVERITIES and level != "off":
            raise ConfigError("--severity level must be error, warning, info or off, got %r" % level)
        result[rule_id.strip()] = level
    return result


def _parse_param_overrides(values: Optional[Sequence[str]]) -> List[Tuple[str, str, Any]]:
    result: List[Tuple[str, str, Any]] = []
    for item in values or []:
        assignment, separator, raw_value = item.partition("=")
        if not separator:
            raise ConfigError("--param expects RULE.KEY=VALUE, got %r" % item)
        rule_id, dot, key = assignment.rpartition(".")
        if not dot or not rule_id or not key:
            raise ConfigError("--param expects RULE.KEY=VALUE, got %r" % item)
        if rule_id not in {spec.id for spec in list_rules()}:
            raise ConfigError("unknown rule %r in --param" % rule_id)
        defaults = next(spec.params for spec in list_rules() if spec.id == rule_id)
        if key not in defaults:
            raise ConfigError(
                "unknown parameter %r for %s (available: %s)"
                % (key, rule_id, ", ".join(sorted(defaults)) or "none")
            )
        result.append((rule_id, key, parse_param_value(raw_value, defaults[key])))
    return result


def _parse_ignore(values: Optional[Sequence[str]]) -> List[Tuple[str, str]]:
    result: List[Tuple[str, str]] = []
    for item in values or []:
        rule_id, separator, question_id = item.partition(":")
        if not rule_id.strip():
            raise ConfigError("--ignore expects RULE[:QUESTION_ID], got %r" % item)
        result.append((rule_id.strip(), question_id.strip() if separator else "*"))
    return result


def _load_effective_config(args: argparse.Namespace) -> Config:
    config = load_config(args.config) if args.config else default_config()
    return config.with_overrides(
        disable=_split_list(args.disable),
        severity=_parse_severity_overrides(args.severity),
        params=_parse_param_overrides(args.param),
        ignore=_parse_ignore(args.ignore),
    )


def _write_text(path: str, text: str) -> None:
    target = Path(path)
    if target.parent and not target.parent.exists():
        raise OSError("output directory does not exist: %s" % target.parent)
    target.write_text(text, encoding="utf-8")


def _resolve_color(choice: str, output: Optional[str]) -> bool:
    if choice == "always":
        return True
    if choice == "never":
        return False
    if output:
        return False
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("TERM", "") == "dumb":
        return False
    return sys.stdout.isatty()


def _lint(args: argparse.Namespace) -> int:
    try:
        config = _load_effective_config(args)
    except ConfigError as exc:
        print("quizlint: configuration error: %s" % exc, file=sys.stderr)
        return 2

    try:
        bank = load_bank(args.bank)
    except LoadError as exc:
        print("quizlint: cannot load bank: %s" % exc, file=sys.stderr)
        return 2

    result = lint_bank(bank, config)

    try:
        if args.format == "json":
            text = render_json(result)
            if args.output:
                _write_text(args.output, text)
                print("JSON report written to %s" % args.output, file=sys.stderr)
            else:
                sys.stdout.write(text)
        elif args.format == "html":
            output = args.output
            if not output:
                if args.bank == "-":
                    print("quizlint: --output is required when reading from stdin", file=sys.stderr)
                    return 2
                output = str(Path(args.bank).with_suffix(".quizlint.html"))
            _write_text(output, render_html(result))
            print("HTML report written to %s" % output, file=sys.stderr)
        else:
            color = _resolve_color(args.color, args.output)
            text = render_terminal(
                result,
                TerminalOptions(
                    color=color,
                    group_by=args.group_by,
                    show_evidence=not args.no_evidence,
                    quiet=args.quiet,
                ),
            )
            if args.output:
                _write_text(args.output, text)
                print("Terminal report written to %s" % args.output, file=sys.stderr)
            else:
                sys.stdout.write(text)
    except OSError as exc:
        print("quizlint: cannot write report: %s" % exc, file=sys.stderr)
        return 2

    return result.exit_code(args.fail_on)


def _rules(args: argparse.Namespace) -> int:
    specs = list_rules()
    if args.category:
        specs = [spec for spec in specs if spec.category == args.category]
        if not specs:
            print("quizlint: no rules in category %r" % args.category, file=sys.stderr)
            return 2
    if args.json:
        payload = [
            {
                "id": spec.id,
                "name": spec.name,
                "category": spec.category,
                "default_severity": spec.default_severity,
                "summary": spec.summary,
                "rationale": spec.rationale,
                "params": spec.params,
            }
            for spec in specs
        ]
        sys.stdout.write(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
        return 0

    id_width = max(len(spec.id) for spec in specs)
    severity_width = max(len(spec.default_severity) for spec in specs)
    category_width = max(len(spec.category) for spec in specs)
    print("%s  %s  %s  %s" % ("ID".ljust(id_width), "SEVERITY".ljust(severity_width), "CATEGORY".ljust(category_width), "RULE"))
    print("-" * (id_width + severity_width + category_width + 58))
    for spec in specs:
        print(
            "%s  %s  %s  %s"
            % (
                spec.id.ljust(id_width),
                spec.default_severity.ljust(severity_width),
                spec.category.ljust(category_width),
                spec.name,
            )
        )
        if spec.params:
            print(" " * (id_width + 2) + "params: " + ", ".join(sorted(spec.params)))
    print()
    print("%d rules. Override severity or parameters with --config, --severity, --param or --disable." % len(specs))
    return 0


def _config(args: argparse.Namespace) -> int:
    try:
        config = load_config(args.config) if args.config else default_config()
    except ConfigError as exc:
        print("quizlint: configuration error: %s" % exc, file=sys.stderr)
        return 2
    sys.stdout.write(json.dumps(config.to_dict(), indent=2, ensure_ascii=False) + "\n")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "lint":
            return _lint(args)
        if args.command == "rules":
            return _rules(args)
        if args.command == "config":
            return _config(args)
    except BrokenPipeError:  # e.g. `quizlint lint ... | head`
        return 0
    parser.print_help()
    return 2
