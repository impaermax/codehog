"""Public interface configuration and language preference."""

from fastapi import APIRouter, Request, Response

from app.api.deps import LANG_COOKIE, CurrentUser
from app.config import settings
from app.schemas.auth import BootstrapOut, LanguageIn
from app.schemas.common import StatusOut
from app.services.i18n import LANGUAGES, get_translations, pick_language
from app.services.presenters import user_out

router = APIRouter(tags=["bootstrap"])


@router.get("/bootstrap", response_model=BootstrapOut)
def bootstrap(request: Request, user: CurrentUser) -> BootstrapOut:
    language = pick_language(request.cookies.get(LANG_COOKIE))
    return BootstrapOut(
        base_path=settings.base_path,
        language=language,
        languages=LANGUAGES,
        translations=get_translations(language),
        contact_email=settings.contact_email,
        user=user_out(user, language) if user else None,
    )


@router.put("/preferences/language", response_model=StatusOut)
def set_language(body: LanguageIn, response: Response) -> StatusOut:
    response.set_cookie(
        LANG_COOKIE,
        pick_language(body.code),
        max_age=60 * 60 * 24 * 365,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        path=settings.base_path or "/",
    )
    return StatusOut()
