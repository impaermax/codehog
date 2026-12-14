"""Pure ORM-to-schema mappers shared by application services."""

from app.models import Course, Item, User, UserItem
from app.schemas.auth import UserOut
from app.schemas.learning import (
    CourseOut,
    LessonSummaryOut,
    ModuleOut,
    SkinOut,
)
from app.services import i18n
from app.services.content_i18n import content_text
from app.services.economy import Economy


def user_out(user: User, language: str = i18n.DEFAULT_LANGUAGE) -> UserOut:
    return UserOut(
        id=user.id,
        username=user.username,
        level=user.level.value,
        level_label=i18n.level_label(language, user.level.value),
        xp=user.xp,
        coins=user.coins,
        balance_display=user.balance_display,
        streak_current=user.streak_current,
        streak_best=user.streak_best,
        rank=user.rank,
        is_admin=user.is_admin,
    )


def course_out(course: Course, language: str = i18n.DEFAULT_LANGUAGE) -> CourseOut:
    opened = course.open_lessons
    return CourseOut(
        id=course.id,
        title=content_text(course.title, language),
        summary=content_text(course.summary, language),
        progress=course.progress,
        modules=[
            ModuleOut(
                id=module.id,
                title=content_text(module.title, language),
                description=content_text(module.description, language),
                lessons=[
                    LessonSummaryOut(
                        id=lesson.id,
                        title=content_text(lesson.title, language),
                        is_completed=lesson.is_completed,
                        is_open=lesson.id in opened,
                    )
                    for lesson in module.lessons
                ],
            )
            for module in course.modules
        ],
    )


def equipped_assets(user: User) -> dict[str, str]:
    return {
        owned.item.slot.value: owned.item.asset_key for owned in user.items if owned.is_equipped
    }


def skin_out(
    item: Item,
    economy: Economy,
    user: User,
    owned: UserItem | None = None,
    language: str = i18n.DEFAULT_LANGUAGE,
) -> SkinOut:
    return SkinOut(
        sku=item.sku,
        name=content_text(item.name, language),
        description=content_text(item.description, language),
        price=item.price,
        effective_price=economy.price(user, item),
        asset_key=item.asset_key,
        tier=item.tier,
        slot=item.slot.value,
        owned=owned is not None,
        is_equipped=bool(owned and owned.is_equipped),
    )
