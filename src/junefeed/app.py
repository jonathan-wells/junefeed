from asyncio import sleep

from textual.app import App
from textual import events, work

from junefeed.models import EntryCollection
from junefeed.state import Config, Keybindings
from junefeed.screens.entry import SingleEntryScreen
from junefeed.screens.entries import EntryCollectionScreen
from junefeed.screens.feeds import FeedScreen
from junefeed.theme import ROSE_PINE, VARIABLE_DEFAULTS


class Junefeed(App):
    """Junefeed is a terminal RSS reader.

    This class provides the core functionality for the Junefeed app. The user
    interface relies on three different screens: EntryCollectionScreen, which
    serves all of the entries for the feeds you have subscribed to. FeedScreen,
    which presents a simple list of subscribed feeds, and SingleEntryScreen,
    which displays more information on a given entry.
    """

    CSS_PATH = 'junefeed.tcss'

    BINDINGS = [
        ('f', 'push_screen("feeds")'),
    ]

    def __init__(self) -> None:
        """Initialize a new Junefeed app instance."""
        super().__init__()
        self.config = Config()
        self.keybindings = Keybindings()
        self.register_theme(ROSE_PINE)
        self.theme = ROSE_PINE.name

    def get_theme_variable_defaults(self) -> dict[str, str]:
        """Fallbacks for Junefeed's colour roles when another theme is active."""
        return VARIABLE_DEFAULTS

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
