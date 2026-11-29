from sqlalchemy.ext.asyncio import AsyncSession

from app.crud import user as user_crud
from app.models import User
from app.schemas.user import UserOut


async def list_teammates(session: AsyncSession, user: User) -> list[UserOut]:
    """Everyone except the caller, for the share picker."""
    return [UserOut.model_validate(u) for u in await user_crud.list_except(session, user.id)]
