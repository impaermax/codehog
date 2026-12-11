"""Administrator analytics and maintenance endpoints."""

from fastapi import APIRouter

from app.api.deps import AdminUser, SessionDep
from app.schemas.admin import AnalyticsOut, BonusIn
from app.schemas.common import StatusOut
from app.services.admin import AdminService

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/stats", response_model=AnalyticsOut)
def stats(_: AdminUser, session: SessionDep) -> AnalyticsOut:
    return AnalyticsOut.model_validate(AdminService(session).collect(), from_attributes=True)


@router.post("/bonus", response_model=StatusOut)
def grant_bonus(body: BonusIn, admin: AdminUser, session: SessionDep) -> StatusOut:
    AdminService(session).grant_to_all(
        body.amount, body.comment or "подарок от команды", admin.username
    )
    return StatusOut()


@router.post("/reset", response_model=StatusOut)
def reset_self(admin: AdminUser, session: SessionDep) -> StatusOut:
    AdminService(session).reset(admin)
    return StatusOut()


@router.post("/reset/{user_id}", response_model=StatusOut)
def reset_user(user_id: int, _: AdminUser, session: SessionDep) -> StatusOut:
    AdminService(session).reset_by_id(user_id)
    return StatusOut()


@router.post("/unlock", response_model=StatusOut)
def unlock_all(admin: AdminUser, session: SessionDep) -> StatusOut:
    AdminService(session).unlock_collection(admin)
    return StatusOut()


@router.post("/complete", response_model=StatusOut)
def complete_course(admin: AdminUser, session: SessionDep) -> StatusOut:
    AdminService(session).complete_course(admin)
    return StatusOut()
