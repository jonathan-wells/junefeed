from typing import Optional

from textual.app import ComposeResult
from textual.widgets import Static
from textual.screen import Screen
from textual import events

from junefeed.models import EntryCollection, Entry
from junefeed.state import Keybindings


class EntryCollectionScreen(Screen):
    """The primary screen for browsing feed data.

    EntryCollectionScreen is the landing screen upon opening the app. It
    provides functionality for scrolling through reads, marking them as read or
    unread, and searching for specific keywords.

    Attributes:
        entry_collection: an EntryCollection instance containing all data from
        feeds. read_entry_collection: an EntryCollection instance containing
        entries marked as read. nwidgets: the number of currently availabe
        widgets. current_entry: the currently highlighted entry.
    """

    def __init__(
        self,
        entry_collection: Optional['EntryCollection'] = None,
        display_read: bool = True,
        idx: int = 0,
    ) -> None:
        """Initialize new EntryCollectionScreen instance."""
        super().__init__()
        # Screens built from the cache are shown before any feeds are fetched.
        self._from_cache = entry_collection is None
        if entry_collection is None:
            self.entry_collection = EntryCollection.from_cached()
        else:
            self.entry_collection = entry_collection
        self.display_read = display_read
        if not self.display_read:
            self.visible_entries = EntryCollection(
                [e for e in self.entry_collection if not e.is_read]
            )
        else:
            self.visible_entries = self.entry_collection
        self.idx = idx

        self._feedpad = 2 + max(
            [len(feed) for feed in self.entry_collection.config.feeds.keys()], default=0
        )
        self.keybindings = Keybindings()

    @property
    def nwidgets(self) -> int:
        """Return the number of currently available widgets."""
        return len(self.widgets)

    @property
    def current_entry(self) -> Optional[Entry]:
        """Return the currently active/highlighted entry, or None if empty."""
        return self[self.idx]

    def entry_to_widget(self, entry):
        widget = Static(entry.oneliner(self._feedpad))
        widget.styles.text_wrap = 'nowrap'
        widget.styles.text_overflow = 'clip'
        return widget

    def build_widgets(self, entry_collection: EntryCollection) -> list:
        widgets = []
        for entry in entry_collection:
            if entry.is_read and self.display_read is False:
                continue
            widget = self.entry_to_widget(entry)
            widgets.append(widget)
        return widgets

    def compose(self) -> ComposeResult:
        self.screen.styles.background = '#191724'
        self.widgets = self.build_widgets(self.visible_entries)
        if not self.widgets:
            # Kept out of self.widgets so it is never treated as an entry.
            yield Static(f'[#908caa]{self.empty_message()}[/]')
        yield from self.widgets

    def empty_message(self) -> str:
        """Explain why the entry list is empty."""
        if not self.entry_collection.config.feeds:
            return 'No feeds yet. Add one with:  june add -n NAME -u URL'
        if len(self.entry_collection) == 0:
            if self._from_cache:
                return 'Fetching feeds…'
            return 'No entries found. Press r to try again.'
        return 'No unread entries. Press t to show read entries.'

    def on_mount(self) -> None:
        self.screen.show_horizontal_scrollbar = True
        self.screen.styles.scrollbar_size_horizontal = 10
        self.screen.styles.scrollbar_size_vertical = 0
        self.highlight_current()

    def go_to(self):
        self.set_focus(self.widgets[self.idx])

    def on_key(self, event: events.Key) -> None:
        """Key-bindings for EntryCollectionScreen."""
        if event.key == 'j' or event.key == 'down':
            self.idx += 1
            self.highlight_current()
            if self.idx >= 15:
                self.scroll_down()

        elif event.key == 'k' or event.key == 'up':
            self.idx -= 1
            self.highlight_current()
            if self.idx <= self.nwidgets - 15:
                self.scroll_up()

    def highlight_current_old(self) -> None:
        """Highlight the currently active entry."""
        if self.nwidgets == 0:
            return
        if self.idx < 0:
            self.idx = 0
        elif self.idx >= self.nwidgets - 1:
            self.idx = self.nwidgets - 1
            above = self[self.idx - 1]
            if above is None:
                return
            self.widgets[self.idx - 1].update(above.oneliner(self._feedpad))
        else:
            above = self[self.idx - 1]
            if above is None:
                raise ValueError(f'No entry found at index {self.idx - 1}')
            below = self[self.idx + 1]
            if below is None:
                raise ValueError(f'No entry found at index {self.idx + 1}')
            self.widgets[self.idx - 1].update(above.oneliner(self._feedpad))
            self.widgets[self.idx + 1].update(below.oneliner(self._feedpad))
        current = self.current_entry
        self.widgets[self.idx].update(current.oneliner(self._feedpad, True))

    def highlight_current(self) -> None:
        """Highlight the currently active entry."""
        if self.nwidgets == 0:  # i.e. nothing to highlight
            return
        # Tether index to bounds of list
        if self.idx < 0:
            self.idx = 0
        elif self.idx >= self.nwidgets - 1:
            self.idx = self.nwidgets - 1

        above = self[self.idx - 1]
        below = self[self.idx + 1]
        current = self.current_entry
        if current is None:
            return

        # If idx is at start of list, do not update above, and vice versa.
        self.widgets[self.idx].update(current.oneliner(self._feedpad, True))
        if above is not None:
            self.widgets[self.idx - 1].update(above.oneliner(self._feedpad))
        if below is not None:
            self.widgets[self.idx + 1].update(below.oneliner(self._feedpad))

    def mark_read(self) -> None:
        """Mark the currently highlighted entry as read."""
        current = self.current_entry
        if current is None:
            return
        current.mark_read()
        if self.display_read:
            self.widgets[self.idx].update(current.oneliner(self._feedpad))
        else:
            self.widgets[self.idx].remove()
            self.widgets.pop(self.idx)
            self.visible_entries.pop(self.idx)
        self.highlight_current()

    def mark_unread(self) -> None:
        """Mark the currently highlighted entry as unread."""
        current = self.current_entry
        if current is None:
            return
        current.mark_unread()
        self.highlight_current()

    def __getitem__(self, idx) -> Optional['Entry']:
        """Get entry by index."""
        if len(self.visible_entries) == 0:
            return None
        elif idx >= len(self.visible_entries):
            return None
        else:
            return self.visible_entries.entries[idx]
