from typing import Optional
from asyncio import sleep

from textual.app import App, ComposeResult
from textual.widgets import Static
from textual.screen import Screen
from textual import events, work

from junefeed.feed import EntryCollection, Entry, Feed
from junefeed.state import Config, Keybindings


class Junefeed(App):
    """Junefeed is a terminal RSS reader.

    This class provides the core functionality for the Junefeed app. The user
    interface relies on three different screens: EntryCollectionScreen, which
    serves all of the entries for the feeds you have subscribed to. FeedScreen,
    which presents a simple list of subscribed feeds, and SingleEntryScreen,
    which displays more information on a given entry.
    """

    BINDINGS = [
        ('f', 'push_screen("feeds")'),
    ]

    def __init__(self) -> None:
        """Initialize a new Junefeed app instance."""
        super().__init__()
        self.config = Config()
        self.keybindings = Keybindings()

    async def on_mount(self) -> None:
        self.install_screen(EntryCollectionScreen(), 'entry_collection')
        self.install_screen(FeedScreen(), 'feeds')
        self._prefetch_refreshed()
        self.push_screen('entry_collection')

    @work(exclusive=True)
    async def _prefetch_refreshed(self):
        self._refreshed_ec_screen = None
        refreshed_entry_collection = await EntryCollection.from_feeds()
        if refreshed_entry_collection.failed_feeds:
            self.notify(
                'Could not fetch: '
                + ', '.join(refreshed_entry_collection.failed_feeds),
                title='Feed error',
                severity='warning',
            )
        self._refreshed_ec_screen = EntryCollectionScreen(refreshed_entry_collection)

        # With nothing cached (e.g. first run) the list is blank, so show the
        # fetch result straight away rather than waiting for a refresh.
        current = self.screen
        if (
            isinstance(current, EntryCollectionScreen)
            and current._from_cache
            and len(current.entry_collection) == 0
        ):
            self.call_later(self.refresh_feeds)

    async def refresh_feeds(self) -> None:
        """Fetches new data from the subscribed feeds."""
        while self._refreshed_ec_screen is None:
            await sleep(0.1)  # Wait for prefetch to complete
        self.pop_screen()
        self.push_screen(self._refreshed_ec_screen)
        self._refreshed_ec_screen = None
        self._prefetch_refreshed()

    async def switch_to_entry(self) -> None:
        """Switches to the currently active, highlighted entry."""
        entry_collection = self.screen
        assert isinstance(entry_collection, EntryCollectionScreen), type(
            entry_collection
        )
        current_entry = entry_collection.current_entry
        if current_entry is not None:
            await self.push_screen(SingleEntryScreen(current_entry))

    def open_entry_link(self) -> None:
        """From a SingleEntryScreen, opens the associated link in the default
        web browser."""
        entry_screen = self.screen
        assert isinstance(entry_screen, SingleEntryScreen)
        self.open_url(entry_screen.entry.link)

    async def toggle_read(self):
        """Toggles display of entries marked as read."""
        current_ec_screen = self.screen
        assert isinstance(current_ec_screen, EntryCollectionScreen)
        entries = current_ec_screen.entry_collection.entries
        idx = current_ec_screen.idx

        # Upon toggling:
        # If displaying read, move idx to the closest preceding unread entry.
        if current_ec_screen.display_read:
            num_read = sum(1 for e in entries[: idx + 1] if e.is_read)
            new_idx = max(0, idx - num_read)

        # Else, map the index among unread entries back to the full list.
        else:
            unread_positions = [i for i, e in enumerate(entries) if not e.is_read]
            if idx < len(unread_positions):
                new_idx = unread_positions[idx]
            else:
                new_idx = max(0, len(entries) - 1)

        # Instantiate the toggled screen and replace current.
        entry_collection_screen = EntryCollectionScreen(
            current_ec_screen.entry_collection,
            display_read=not current_ec_screen.display_read,
            idx=new_idx,
        )

        self.pop_screen()
        await self.push_screen(entry_collection_screen)
        if entry_collection_screen.nwidgets == 0:
            return
        entry_collection_screen.widgets[0].scroll_to_widget(
            # TODO: edit this to avoid magic-number scroll threshold
            entry_collection_screen.widgets[
                min(entry_collection_screen.nwidgets - 1, new_idx + 15)
            ],
            animate=False,
            immediate=True,
        )

    async def on_key(self, event: events.Key) -> None:
        """Key-bindings for interacting with the Junefeed app.

        Attributes:
            event: an individual key-press event.
        """
        if isinstance(self.screen, SingleEntryScreen):
            scname = 'single_entry_screen'

            if event.key in self.keybindings.get_key(scname, 'open'):
                self.open_entry_link()

            elif event.key in self.keybindings.get_key(scname, 'mark_read_unread'):
                if self.screen.entry.is_read:
                    self.screen.mark_unread()
                else:
                    self.screen.mark_read()

            elif event.key in self.keybindings.get_key(scname, 'previous_screen'):
                ec_screen = self.get_screen('entry_collection', EntryCollectionScreen)
                current = ec_screen.current_entry
                if current is not None and current.is_read:
                    ec_screen.mark_read()
                await self.pop_screen()

        elif isinstance(self.screen, EntryCollectionScreen):
            scname = 'entry_collection_screen'
            if event.key in self.keybindings.get_key(scname, 'open'):
                await self.switch_to_entry()

            elif event.key in self.keybindings.get_key(scname, 'mark_read_unread'):
                current = self.screen.current_entry
                if current is None:
                    return
                if current.is_read:
                    self.screen.mark_unread()
                else:
                    self.screen.mark_read()

            elif event.key in self.keybindings.get_key(scname, 'refresh'):
                await self.refresh_feeds()

            elif event.key in self.keybindings.get_key(scname, 'hide_read'):
                await self.toggle_read()

            elif event.key in self.keybindings.get_key(scname, 'quit'):
                self.screen.entry_collection.cache_entries()
                self.exit()

        elif isinstance(self.screen, FeedScreen):
            scname = 'feed_screen'
            if event.key in self.keybindings.get_key(scname, 'previous_screen'):
                self.get_screen(
                    'entry_collection', EntryCollectionScreen
                ).entry_collection.cache_entries()
                await self.pop_screen()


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


class FeedScreen(Screen):
    def __init__(self):
        super().__init__()
        config = Config()
        self.feeds = [Feed(url, name) for (name, url) in config.feeds.items()]

    def compose(self) -> ComposeResult:
        self.screen.styles.background = '#191724'
        self.widgets = []
        for feed in self.feeds:
            widget = Static(str(feed))
            widget.styles.text_wrap = 'nowrap'
            widget.styles.text_overflow = 'clip'
            self.widgets.append(widget)
        yield from self.widgets
