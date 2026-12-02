from fastapi import APIRouter

from auth.auth_utils import CurrentUser
from models.gnosis_model import UserModel
from routes.api_schemas import MeResponse

router = APIRouter(prefix="/me", tags=["me"])


@router.get("", response_model=MeResponse)
def get_me(user: CurrentUser) -> UserModel:
    return user
