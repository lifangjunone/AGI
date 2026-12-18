"""Report renderers: terminal, JSON and static HTML."""

from .html import render_html
from .json_report import build_report, render_json
from .terminal import TerminalOptions, render_terminal

__all__ = ["build_report", "render_json", "render_terminal", "TerminalOptions", "render_html"]
