import pytest
from textual.widgets import Static
from junefeed.app import SingleEntryScreen


@pytest.fixture
def single_entry_screen(entry):
    return SingleEntryScreen(entry)


@pytest.fixture
def widget(entry):
    return Static(str(entry))


class TestSinglEntryScreen:
    def test_compose(self, entry, single_entry_screen):
        widgets = list(single_entry_screen.compose())
        assert len(widgets) == 1
        widget = widgets[0]
        assert isinstance(widget, Static)
        assert entry.title in str(widget.render())
        assert entry.summary in str(widget.render())

    def test_mark_read(self, entry, widget):
        entry.is_read = False
        single_entry_screen = SingleEntryScreen(entry)
        assert entry.is_read == single_entry_screen.entry.is_read
        single_entry_screen.widget = widget
        single_entry_screen.mark_read()
        assert entry.is_read
        assert entry.is_read == single_entry_screen.entry.is_read

    def test_mark_unread(self, entry, single_entry_screen, widget):
        assert entry.is_read == single_entry_screen.entry.is_read
        single_entry_screen.widget = widget
        single_entry_screen.mark_unread()
        assert not entry.is_read
        assert entry.is_read == single_entry_screen.entry.is_read
