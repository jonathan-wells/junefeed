import pytest
import yaml
import json


class TestConfig:
    """Test class for Config methods"""

    def test_add_feed(self, config):
        """New that feeds added correctly and existing not overwritten."""
        config.add_feed('test', 'www.test.com/rss')
        assert len(config.feeds) == 2
        assert 'test' in config.feeds.keys()
        assert 'www.test.com/rss' in config.feeds.values()

        with pytest.raises(KeyError):
            config.add_feed('test', 'url')
        with pytest.raises(KeyError):
            config.add_feed('test2', 'www.test.com/rss')

    def test_remove_feed(self, config):
        """Test feed removal."""
        config.remove_feed('nature')
        assert len(config.feeds) == 0

    def test_write_config(self, config):
        """Test that config is correctly written."""
        config.write_config()
        with open(config.config_file, 'r') as file:
            data = yaml.safe_load(file)
        assert config._config == data


class TestHistory:
    """Test class for History methods"""

    def test_write_history(self, history):
        """Test that history is correctly written."""
        history._history.append(
            {
                'feed': 'nature2',
                'title': 'test2',
                'summary': 'abstract goes here2',
                'link': 'www.nature.com2',
                'date': '01/01/2001',
                'is_read': True,
            }
        )
        history.write_history()
        with open(history.history_file, 'r') as file:
            data = json.load(file)
        assert len(data) == 2
        for key in ['feed', 'title', 'summary', 'link']:
            assert data[1][key][-1] == '2'
        assert data[1]['date'] == '01/01/2001'
        assert data[1]['is_read'] is True
