import pytest
import tempfile
import json
from pathlib import Path

from junefeed.state import Config, History
from junefeed.models import Entry, EntryCollection, Feed


@pytest.fixture
def config():
    """Mocked Config instance fixture."""
    mock_config = Config()
    temp_config_file = tempfile.NamedTemporaryFile(
        mode='w', suffix='.yaml', delete=False
    )
    mock_config.config_file = Path(temp_config_file.name)
    mock_config._config = {
        'feeds': [
            {'name': 'nature', 'url': 'https://www.nature.com/nature.rss'},
        ]
    }
    mock_config.feeds = {'nature': 'https://www.nature.com/nature.rss'}
    return mock_config


@pytest.fixture
def history():
    """Mocked History instance fixture."""
    mock_history = History()
    mock_history._history = [
        {
            'feed': 'nature',
            'title': 'test',
            'summary': 'abstract goes here',
            'link': 'www.nature.com',
            'date': '15/07/2025',
            'is_read': True,
        }
    ]
    temp_history_file = tempfile.NamedTemporaryFile(
        mode='w', suffix='.json', delete=False
    )
    mock_history.history_file = Path(temp_history_file.name)
    with open(mock_history.history_file, 'w') as file:
        json.dump(mock_history._history, file)
    return mock_history


@pytest.fixture
def entry():
    """Mocked Entry instance fixture."""
    return Entry(
        feed='nature',
        title='test',
        summary='abstract goes here',
        link='www.nature.com',
        date='15/07/2025',
        is_read=True,
    )


@pytest.fixture
def entry_collection(entry, config, history):
    """Mocked EntryCollection instance fixture."""
    mock_entry_collection = EntryCollection(entries=[entry])
    mock_entry_collection.config = config
    mock_entry_collection.history = history
    return mock_entry_collection


@pytest.fixture
def feed(entry):
    """Mocked Feed instance fixture."""
    mock_feed = Feed(url='https://www.nature.com/nature.rss', name='nature')
    mock_feed._entries = [entry]
    return mock_feed


@pytest.fixture()
def json_entry():
    """JSON entry data fixture."""
    return {
        'feed': 'nature',
        'title': 'test',
        'summary': 'abstract goes here',
        'link': 'www.nature.com',
        'date': '15/07/2025',
        'is_read': True,
    }
