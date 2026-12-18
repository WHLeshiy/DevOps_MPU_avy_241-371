from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from src.database import Base
from src.time_utils import utc_now_naive


class User(Base):
    """
    Пользователь системы.

    Возможные роли:
    - seller;
    - buyer;
    - admin.
    """

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(String(50), default="buyer", nullable=False)
    balance = Column(Float, default=10000.0)

    created_at = Column(
        DateTime,
        default=utc_now_naive,
        nullable=False,
    )

    lots = relationship(
        "Lot",
        back_populates="seller",
        cascade="all, delete-orphan",
    )

    bids = relationship(
        "Bid",
        back_populates="bidder",
        cascade="all, delete-orphan",
    )


class Lot(Base):
    """
    Аукционный лот.
    """

    __tablename__ = "lots"

    id = Column(Integer, primary_key=True, index=True)

    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    category = Column(
        String(50), nullable=False, default="other", server_default="other", index=True
    )

    starting_price = Column(Float, nullable=False)
    current_price = Column(Float, nullable=False)
    min_bid_increment = Column(Float, default=100.0, nullable=False)

    status = Column(
        String(50),
        default="ACTIVE",
        nullable=False,
    )

    seller_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
    )

    start_time = Column(
        DateTime,
        default=utc_now_naive,
        nullable=False,
    )

    end_time = Column(
        DateTime,
        nullable=False,
    )

    created_at = Column(
        DateTime,
        default=utc_now_naive,
        nullable=False,
    )

    seller = relationship(
        "User",
        back_populates="lots",
    )

    bids = relationship(
        "Bid",
        back_populates="lot",
        cascade="all, delete-orphan",
        order_by="Bid.amount.desc()",
    )

    sale = relationship(
        "Sale",
        back_populates="lot",
        uselist=False,
    )


class Bid(Base):
    """
    Ставка пользователя на аукционный лот.
    """

    __tablename__ = "bids"

    id = Column(Integer, primary_key=True, index=True)

    lot_id = Column(
        Integer,
        ForeignKey("lots.id"),
        nullable=False,
    )

    bidder_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
    )

    amount = Column(
        Float,
        nullable=False,
    )

    created_at = Column(
        DateTime,
        default=utc_now_naive,
        nullable=False,
    )

    lot = relationship(
        "Lot",
        back_populates="bids",
    )

    bidder = relationship(
        "User",
        back_populates="bids",
    )


class Sale(Base):
    """
    Финансовая сделка по результатам аукциона.
    """

    __tablename__ = "sales"

    id = Column(Integer, primary_key=True, index=True)

    lot_id = Column(
        Integer,
        ForeignKey("lots.id"),
        nullable=False,
    )

    buyer_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
    )

    seller_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
    )

    final_price = Column(
        Float,
        nullable=False,
    )

    closed_at = Column(
        DateTime,
        default=utc_now_naive,
        nullable=False,
    )

    lot = relationship(
        "Lot",
        back_populates="sale",
    )
