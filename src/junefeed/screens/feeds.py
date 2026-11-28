from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Static

from junefeed.state import Config
from junefeed.models import Feed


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
