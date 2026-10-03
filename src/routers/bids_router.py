from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from src.auth import get_current_user
from src.database import get_db
from src.models import Bid, Lot, Sale, User
from src.schemas import BidCreate, BidResponse, SaleResponse
from src.time_utils import utc_now_naive

router = APIRouter(tags=["Bids and Sales"])

DatabaseSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post(
    "/api/lots/{lot_id}/bids",
    response_model=BidResponse,
    status_code=status.HTTP_201_CREATED,
)
def place_bid(
    lot_id: int,
    bid_in: BidCreate,
    current_user: CurrentUser,
    db: DatabaseSession,
):
    """Размещает ставку на лот."""
    lot = (
        db.query(Lot)
        .filter(Lot.id == lot_id)
        .first()
    )

    if lot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Лот с указанным ID не найден",
        )

    now = utc_now_naive()

    if lot.status != "ACTIVE" or lot.end_time <= now:
        lot.status = "COMPLETED"
        db.commit()

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Аукцион завершен, новые ставки не принимаются",
        )

    if lot.seller_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Продавец не может делать ставки на собственный лот",
        )

    if lot.bids:
        min_required_amount = (
            lot.current_price
            + lot.min_bid_increment
        )
    else:
        min_required_amount = lot.starting_price

    if bid_in.amount < min_required_amount:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Сумма ставки ({bid_in.amount} руб.) "
                f"должна быть не менее "
                f"{min_required_amount} руб."
            ),
        )

    bid = Bid(
        lot_id=lot.id,
        bidder_id=current_user.id,
        amount=bid_in.amount,
    )

    db.add(bid)

    lot.current_price = bid_in.amount

    db.commit()
    db.refresh(bid)

    existing_sale = (
        db.query(Sale)
        .filter(Sale.lot_id == lot.id)
        .first()
    )

    if existing_sale is None:
        sale = Sale(
            lot_id=lot.id,
            buyer_id=current_user.id,
            seller_id=lot.seller_id,
            final_price=bid_in.amount,
        )

        db.add(sale)

    else:
        existing_sale.buyer_id = current_user.id
        existing_sale.final_price = bid_in.amount

    db.commit()

    response = BidResponse.model_validate(bid)
    response.bidder_name = current_user.full_name

    return response


@router.get(
    "/api/reports/sales",
    response_model=list[SaleResponse],
)
def get_sales_report(
    db: DatabaseSession,
):
    """Возвращает список сделок."""
    return (
        db.query(Sale)
        .order_by(Sale.closed_at.desc())
        .all()
    )