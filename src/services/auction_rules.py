"""Business rules shared by API and independent unit tests."""

from sqlalchemy.orm import Session

from src.models import Lot, Sale
from src.time_utils import utc_now_naive


def minimum_bid_amount(current_price: float, increment: float) -> float:
    """The minimum acceptable bid, INCLUDING the very first bid."""
    return current_price + increment


def close_expired_lot(lot: Lot, db: Session) -> bool:
    """Close an expired auction and record at most one sale for the winning bid.

    Callers own the transaction and commit. Returns whether state was changed.
    """
    if lot.end_time > utc_now_naive():
        return False

    changed = False
    if lot.status == "ACTIVE":
        lot.status = "COMPLETED"
        changed = True

    if lot.status == "COMPLETED" and lot.sale is None and lot.bids:
        winning_bid = max(lot.bids, key=lambda bid: bid.amount)
        db.add(
            Sale(
                lot_id=lot.id,
                buyer_id=winning_bid.bidder_id,
                seller_id=lot.seller_id,
                final_price=winning_bid.amount,
            )
        )
        changed = True

    return changed
