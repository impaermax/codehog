"""Shop and wheel API contracts."""

from pydantic import BaseModel

from app.schemas.auth import UserOut
from app.schemas.learning import SkinOut, WheelSectorOut


class WheelStateOut(BaseModel):
    spins: int
    coins: int
    sectors: list[WheelSectorOut]


class WheelSpinOut(BaseModel):
    sector: int
    coins_won: int
    coins: int
    spins_left: int


class TierOut(BaseModel):
    tier: int
    skins: list[SkinOut]


class ShopOut(BaseModel):
    user: UserOut
    equipped: dict[str, str]
    tiers: list[TierOut]
    unlocked_tier: int
    free_starter: bool


class PurchaseOut(BaseModel):
    ok: bool = True
    coins: int
    equipped: bool
    slot: str
    asset: str


class EquipOut(BaseModel):
    ok: bool = True
    equipped: bool
    slot: str
    asset: str
