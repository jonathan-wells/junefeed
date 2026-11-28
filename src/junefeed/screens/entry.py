from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Static

from junefeed.models import Entry


class SingleEntryScreen(Screen):
    def __init__(self, entry: Entry):
        super().__init__()
        self.entry = entry

    def compose(self) -> ComposeResult:
        self.screen.styles.background = '#191724'
        self.widget = Static(str(self.entry))
        yield self.widget

    def mark_read(self) -> None:
        """Mark the entry as read."""
        self.entry.mark_read()
        self.widget.update(str(self.entry))

    def mark_unread(self) -> None:
        """Mark the entry as unread."""
        self.entry.mark_unread()
        self.widget.update(str(self.entry))
