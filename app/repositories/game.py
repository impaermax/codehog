"""Persistence operations for the hedgehog catalogue and inventory."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Item, UserItem


class GameRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def item_by_sku(self, sku: str, *, active_only: bool = False) -> Item | None:
        query = select(Item).where(Item.sku == sku)
        if active_only:
            query = query.where(Item.is_active.is_(True))
        return self.session.scalar(query)

    def starter_items(self) -> list[Item]:
        return list(
            self.session.scalars(
                select(Item)
                .where(Item.tier == 1, Item.is_active.is_(True))
                .order_by(Item.sort_order)
            )
        )

    def catalogue(self) -> list[Item]:
        return list(
            self.session.scalars(
                select(Item)
                .where(Item.is_active.is_(True), Item.tier >= 1)
                .order_by(Item.sort_order)
            )
        )

    def owned_item(self, user_id: int, item_id: int) -> UserItem | None:
        return self.session.scalar(
            select(UserItem).where(UserItem.user_id == user_id, UserItem.item_id == item_id)
        )
