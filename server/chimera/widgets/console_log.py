from __future__ import annotations

import time
from datetime import datetime

from textual.app import ComposeResult
from textual.widgets import RichLog, Static
from textual.containers import Vertical
from rich.text import Text


_SEVERITY_STYLES = {
    "info": "green",
    "warn": "yellow",
    "error": "bold red",
    "stego": "magenta",
    "cmd": "cyan",
    "session": "bold bright_green",
}


class ConsoleLogWidget(Vertical):
    DEFAULT_CSS = """
    ConsoleLogWidget {
        width: 1fr;
        border: solid $accent;
        background: $surface;
        padding: 0 1;
    }

    ConsoleLogWidget #log-header {
        width: 100%;
        text-align: center;
        color: $text;
        text-style: bold;
        padding: 1 0;
    }

    ConsoleLogWidget RichLog {
        height: 1fr;
        scrollbar-size: 1 1;
    }
    """

    def compose(self) -> ComposeResult:
        yield Static(
            "📡 [bold cyan]CONSOLE[/bold cyan]", id="log-header"
        )
        yield RichLog(
            id="console-log",
            highlight=True,
            markup=True,
            wrap=True,
            max_lines=2000,
        )

    def write_log(
        self,
        message: str,
        severity: str = "info",
    ) -> None:
        log_widget: RichLog = self.query_one("#console-log", RichLog)
        ts = datetime.now().strftime("%H:%M:%S")
        style = _SEVERITY_STYLES.get(severity, "white")
        tag = severity.upper().ljust(7)
        log_widget.write(
            Text.from_markup(
                f"[dim]{ts}[/dim] [{style}]{tag}[/{style}] {message}"
            )
        )
