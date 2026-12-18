import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from src.auth import get_current_user
from src.database import get_db
from src.models import Lot, User
from src.schemas import LotCreate, LotResponse
from src.services.auction_rules import close_expired_lot
from src.time_utils import utc_now_naive

router = APIRouter(
    prefix="/api/lots",
    tags=["Auction Lots"],
)

DatabaseSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.get(
    "",
    response_model=list[LotResponse],
)
def list_lots(
    db: DatabaseSession,
    status_filter: str | None = Query(None, alias="status"),
    category: str | None = Query(None),
    max_price: int | None = Query(None, ge=0),
):
    """Возвращает список лотов."""
    query = db.query(Lot)

    lots = query.order_by(
        Lot.created_at.desc(),
    ).all()

    changed = False
    for lot in lots:
        if close_expired_lot(lot, db):
            changed = True

    if changed:
        db.commit()

    result = []

    for lot in lots:
        if status_filter and status_filter.upper() != "ALL" and lot.status != status_filter.upper():
            continue
        if max_price is not None and lot.current_price > max_price:
            continue
        if category and lot.category != category:
            continue
        response = LotResponse.model_validate(lot)

        response.seller_name = lot.seller.full_name if lot.seller else "Неизвестен"

        for bid in response.bids:
            bidder = db.query(User).filter(User.id == bid.bidder_id).first()

            bid.bidder_name = bidder.full_name if bidder else "Неизвестен"

        result.append(response)

    return result


@router.post(
    "",
    response_model=LotResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_lot(
    lot_in: LotCreate,
    current_user: CurrentUser,
    db: DatabaseSession,
):
    """Создаёт новый лот (только продавец)."""
    if current_user.role != "seller":
        raise HTTPException(status_code=403, detail="Только продавец может создавать лот")
    now = utc_now_naive()

    end_time = now + datetime.timedelta(
        hours=lot_in.duration_hours,
    )

    lot = Lot(
        title=lot_in.title,
        description=lot_in.description,
        category=lot_in.category,
        starting_price=lot_in.starting_price,
        current_price=lot_in.starting_price,
        min_bid_increment=lot_in.min_bid_increment,
        status="ACTIVE",
        seller_id=current_user.id,
        start_time=now,
        end_time=end_time,
    )

    db.add(lot)
    db.commit()
    db.refresh(lot)

    response = LotResponse.model_validate(lot)
    response.seller_name = current_user.full_name

    return response


@router.get(
    "/{lot_id}",
    response_model=LotResponse,
)
def get_lot(
    lot_id: int,
    db: DatabaseSession,
):
    """Возвращает информацию о лоте."""
    lot = db.query(Lot).filter(Lot.id == lot_id).first()

    if lot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Лот с указанным ID не найден",
        )

    if close_expired_lot(lot, db):
        db.commit()
        db.refresh(lot)

    response = LotResponse.model_validate(lot)

    response.seller_name = lot.seller.full_name if lot.seller else "Неизвестен"

    for bid in response.bids:
        bidder = db.query(User).filter(User.id == bid.bidder_id).first()

        bid.bidder_name = bidder.full_name if bidder else "Неизвестен"

    return response
