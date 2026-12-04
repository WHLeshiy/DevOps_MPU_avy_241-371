"""Domain rules without HTTP and without touching PostgreSQL tables."""

import pytest

from src.services.auction_rules import minimum_bid_amount

pytestmark = pytest.mark.unit


def test_minimum_first_bid_includes_increment():
    assert minimum_bid_amount(5000, 500) == 5500


def test_minimum_followup_bid_includes_increment():
    assert minimum_bid_amount(5500, 500) == 6000


def test_small_fractional_bid_increment():
    assert minimum_bid_amount(10, 0.5) == 10.5
