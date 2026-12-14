"""Shop and wheel application service."""

from sqlalchemy.orm import Session

from app.models import User
from app.repositories.game import GameRepository
from app.schemas.game import EquipOut, PurchaseOut, ShopOut, TierOut, WheelSpinOut, WheelStateOut
from app.schemas.learning import WheelSectorOut
from app.services.economy import SECTORS, Economy, EconomyError
from app.services.exceptions import ResourceNotFoundError
from app.services.i18n import DEFAULT_LANGUAGE
from app.services.presenters import equipped_assets, skin_out, user_out


class GameService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.items = GameRepository(session)
        self.economy = Economy(session)

    def wheel_state(self, user: User) -> WheelStateOut:
        return WheelStateOut(
            spins=self.economy.available_spins(user),
            coins=user.coins,
            sectors=[WheelSectorOut(coins=coins, weight=weight) for coins, weight in SECTORS],
        )

    def spin(self, user: User) -> WheelSpinOut:
        result = self.economy.spin(user)
        return WheelSpinOut(
            sector=result.sector_index,
            coins_won=result.coins_won,
            coins=user.coins,
            spins_left=self.economy.available_spins(user),
        )

    def shop(self, user: User, language: str = DEFAULT_LANGUAGE) -> ShopOut:
        owned = {entry.item_id: entry for entry in user.items}
        grouped: dict[int, list] = {}
        for item in self.items.catalogue():
            grouped.setdefault(item.tier, []).append(
                skin_out(item, self.economy, user, owned.get(item.id), language)
            )
        return ShopOut(
            user=user_out(user, language),
            equipped=equipped_assets(user),
            tiers=[TierOut(tier=tier, skins=skins) for tier, skins in sorted(grouped.items())],
            unlocked_tier=self.economy.unlocked_tier(user),
            free_starter=not self.economy.has_skin(user),
        )

    def buy(self, sku: str, user: User) -> PurchaseOut:
        item = self.items.item_by_sku(sku, active_only=True)
        if item is None:
            raise ResourceNotFoundError("error.item_not_found")
        purchase = self.economy.buy(user, item)
        return PurchaseOut(
            coins=user.coins,
            equipped=purchase.is_equipped,
            slot=item.slot.value,
            asset=item.asset_key,
        )

    def equip(self, sku: str, user: User) -> EquipOut:
        item = self.items.item_by_sku(sku)
        owned = self.items.owned_item(user.id, item.id) if item else None
        if owned is None:
            raise ResourceNotFoundError("error.item_not_owned")
        self.economy.equip(user, owned)
        self.session.commit()
        return EquipOut(
            equipped=owned.is_equipped,
            slot=item.slot.value,
            asset=item.asset_key,
        )


__all__ = ["EconomyError", "GameService"]
