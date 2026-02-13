"""Agent list widget — Left Panel.

Displays active agents in a DataTable with live status indicators:
  • Green  = online  (last_seen < 30 s)
  • Gray   = offline
  • Blink  = new     (first_seen < 10 s)
"""

from __future__ import annotations

from textual.app import ComposeResult
from textual.reactive import reactive
from textual.widgets import DataTable, Static
from textual.containers import Vertical
from rich.text import Text

from chimera.database import AgentRecord


class AgentListWidget(Vertical):
    """Left panel showing connected agents."""

    DEFAULT_CSS = """
    AgentListWidget {
        width: 38;
        min-width: 32;
        border: solid $accent;
        background: $surface;
        padding: 0 1;
    }

    AgentListWidget #agent-header {
        width: 100%;
        text-align: center;
        color: $text;
        text-style: bold;
        padding: 1 0;
    }

    AgentListWidget DataTable {
        height: 1fr;
    }
    """

    agents: reactive[list[AgentRecord]] = reactive(list, always_update=True)

    def compose(self) -> ComposeResult:
        yield Static("🐉 [bold cyan]AGENTS[/bold cyan]", id="agent-header")
        table = DataTable(id="agent-table", zebra_stripes=True, cursor_type="row")
        table.add_columns("Host", "IP", "Status")
        yield table

    def watch_agents(self, agents: list[AgentRecord]) -> None:
        """Rebuild the table when agents list updates."""
        table: DataTable = self.query_one("#agent-table", DataTable)
        table.clear()
        for agent in agents:
            status = self._status_label(agent)
            hostname = Text(agent.hostname, style="bold white")
            ip_text = Text(agent.ip, style="dim white")
            table.add_row(hostname, ip_text, status, key=agent.id)

    @staticmethod
    def _status_label(agent: AgentRecord) -> Text:
        if agent.is_new and agent.is_online:
            return Text("● NEW", style="bold blink green")
        if agent.is_online:
            return Text("● ONLINE", style="bold green")
        return Text("○ OFFLINE", style="dim white")
