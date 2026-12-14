"""Wheel and hedgehog-shop endpoints."""

from fastapi import APIRouter

from app.api.deps import Language, RequiredUser, SessionDep
from app.schemas.game import EquipOut, PurchaseOut, ShopOut, WheelSpinOut, WheelStateOut
from app.services.game import GameService

router = APIRouter(tags=["game"])


@router.get("/wheel/state", response_model=WheelStateOut)
def wheel_state(user: RequiredUser, session: SessionDep) -> WheelStateOut:
    return GameService(session).wheel_state(user)


@router.post("/wheel/spin", response_model=WheelSpinOut)
def spin_wheel(user: RequiredUser, session: SessionDep) -> WheelSpinOut:
    return GameService(session).spin(user)


@router.get("/shop", response_model=ShopOut)
def shop(user: RequiredUser, session: SessionDep, language: Language) -> ShopOut:
    return GameService(session).shop(user, language)


@router.post("/shop/buy/{sku}", response_model=PurchaseOut)
def buy_skin(sku: str, user: RequiredUser, session: SessionDep) -> PurchaseOut:
    return GameService(session).buy(sku, user)


@router.post("/shop/equip/{sku}", response_model=EquipOut)
def equip_skin(sku: str, user: RequiredUser, session: SessionDep) -> EquipOut:
    return GameService(session).equip(sku, user)
