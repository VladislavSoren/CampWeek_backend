from core.vk_client import fetch_profile
import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.params import Path

# from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import RedirectResponse

from api_v1.auth.auth_bearer import JWTBearerAccess, check_access_token
from api_v1.auth.auth_handler import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
)
from api_v1.user import crud
from api_v1.user.dependencies import user_by_id
from api_v1.user.schemas import User, UserCreate, UserUpdatePartial
from core.config import settings
from core.models import db_helper

# router
router = APIRouter(
    tags=["User"],
)


# check access
@router.post("/check_access/")
async def check_access(
    request: Request,
):
    access_token_str = request.headers.get("Authorization")
    if check_access_token(access_token_str):
        return {"access": True}


# @router.post('/refresh', response_class=Response)
@router.get("/refresh/")
async def refresh(
    request: Request,
):
    refresh_token = request.cookies.get("refresh_token")
    decoded_refresh_token = decode_refresh_token(refresh_token)
    token = create_access_token(int(decoded_refresh_token.get("sub")))
    return {"access_token": token}


@router.get("/vk_auth_start/", status_code=status.HTTP_200_OK)
async def vk_auth_start(request: Request):
    callback_url = str(request.url).replace("vk_auth_start", "vk_auth_callback")
    vk_auth_url = settings.vk_auth_url + f"&redirect_uri={callback_url}"
    return RedirectResponse(vk_auth_url)


# login
@router.get("/vk_auth_callback/", response_class=RedirectResponse)
async def vk_auth_callback(
    request: Request,
    response: Response,
    session: AsyncSession = Depends(db_helper.scoped_session_dependency),
):
    code = request.query_params.get("code")
    if not code:
        raise HTTPException(status_code=400, detail="Code not provided")
    redirect_uri = str(request.url.replace(query=""))
    vk_user_info = await fetch_profile(
        settings.access_token_url, settings.user_info_request_url, code, redirect_uri
    )

    date_string = vk_user_info.get("bdate")
    if date_string:
        try:
            parsed_date = datetime.datetime.strptime(date_string, "%d.%m.%Y")
        except ValueError:
            parsed_date = None
    else:
        parsed_date = None

    city = None
    if vk_user_info.get("city") is not None:
        city = vk_user_info.get("city")["title"]

    vk_id = str(vk_user_info["id"])

    user = UserCreate(
        vk_id=vk_id,
        first_name=vk_user_info["first_name"],
        last_name=vk_user_info["last_name"],
        sex=vk_user_info.get("sex"),
        city=city,
        bdate=parsed_date,
        vk_group=None,
    )

    # creating user
    _ = await crud.create_user(session=session, user_in=user)

    # get created user
    created_user = await crud.get_user_by_vk_id(session=session, user_vk_id=vk_id)

    # set redirect response
    response = RedirectResponse(
        url=settings.ACCOUNT_PAGE_URL, status_code=status.HTTP_303_SEE_OTHER
    )

    # add cookie in response
    response.set_cookie(
        key="access_token", value=create_access_token(created_user.id), httponly=False
    )
    response.set_cookie(
        key="refresh_token", value=create_refresh_token(created_user.id), httponly=True
    )

    return response


# work!
@router.get("/cookieset", response_class=RedirectResponse)
def cookie_set2() -> RedirectResponse:
    token = "fake_token"
    response = RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
    response.set_cookie(key="token", value=token)
    return response


@router.get("/", response_model=list[User])
async def get_users(
    session: AsyncSession = Depends(db_helper.scoped_session_dependency),
):
    return await crud.get_users(session=session)


@router.get("/all/", response_model=list[User])
async def get_all_users(
    request: Request,
    access_token_info: dict = Depends(JWTBearerAccess()),
    session: AsyncSession = Depends(db_helper.scoped_session_dependency),
):
    # Get header
    # access_token = request.headers.get('access_token')

    return await crud.get_all_users(session=session)


@router.get("/{user_id}/", response_model=User)
async def get_user(
    user: User = Depends(user_by_id),
):
    return user


@router.patch("/{user_id}/", response_model=User)
async def update_user_partial(
    user_update: UserUpdatePartial,
    user: User = Depends(user_by_id),
    session: AsyncSession = Depends(db_helper.scoped_session_dependency),
):
    return await crud.update_user(
        user_update=user_update,
        user=user,
        session=session,
        partial=True,
    )


@router.patch("/{user_id}/restore/", response_model=User)
async def user_restore(
    user_id: Annotated[int, Path],
    session: AsyncSession = Depends(db_helper.scoped_session_dependency),
):
    await crud.restore_user(
        user_id=user_id,
        session=session,
    )

    return await user_by_id(user_id, session)


@router.delete("/{user_id}/delete/", response_model=dict)
async def user_archive(
    user_id: Annotated[int, Path],
    session: AsyncSession = Depends(db_helper.scoped_session_dependency),
):
    await crud.archive_user(
        user_id=user_id,
        session=session,
    )
    return {"msg": f"User {user_id} was archived!"}
