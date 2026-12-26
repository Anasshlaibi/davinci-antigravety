from unittest.mock import MagicMock
from editor_mode.__main__ import source_matches


def test_fractional_rate_offsets():
    item = MagicMock()
    item.GetSourceStartFrame.return_value = 456
    item.GetLeftOffset.return_value = 457
    assert source_matches(item, 457)
    item.GetLeftOffset.return_value = 456
    assert not source_matches(item, 457)
    item.GetLeftOffset.return_value = 458
    assert not source_matches(item, 458)
