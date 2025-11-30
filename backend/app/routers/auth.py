import secrets
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models, schemas
from ..db import get_session
from ..services import tiktok_client

router = APIRouter(prefix="/auth", tags=["auth"])


def get_db():
    with get_session() as session:
        yield session


@router.get("/login", response_model=schemas.AuthURLResponse)
def login_redirect(state: str = Query(default_factory=lambda: secrets.token_hex(8))):
    url = tiktok_client.build_auth_url(state)
    return schemas.AuthURLResponse(authorization_url=url)


@router.get("/callback", response_model=schemas.TikTokUser)
def auth_callback(code: str, state: str, db: Session = Depends(get_db)):
    token_payload = tiktok_client.exchange_code_for_token(code)
    token_data = tiktok_client.parse_token_payload(token_payload)
    user_info = tiktok_client.fetch_user_info(token_data["access_token"])
    external_user_id = user_info.get("user", {}).get("open_id")
    if not external_user_id:
        raise HTTPException(status_code=400, detail="Missing user id in TikTok response")

    account = (
        db.query(models.TikTokAccount).filter(models.TikTokAccount.external_user_id == external_user_id).one_or_none()
    )
    if not account:
        account = models.TikTokAccount(
            external_user_id=external_user_id,
            display_name=user_info.get("user", {}).get("display_name"),
            avatar_url=user_info.get("user", {}).get("avatar_url"),
            **token_data,
        )
        db.add(account)
    else:
        account.access_token = token_data["access_token"]
        account.refresh_token = token_data["refresh_token"]
        account.token_expires_at = token_data["token_expires_at"]
        account.refresh_expires_at = token_data["refresh_expires_at"]
        account.display_name = user_info.get("user", {}).get("display_name")
        account.avatar_url = user_info.get("user", {}).get("avatar_url")

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Failed to persist TikTok account")

    return schemas.TikTokUser(
        external_user_id=external_user_id,
        display_name=account.display_name,
        avatar_url=account.avatar_url,
    )


@router.post("/refresh", response_model=schemas.TikTokUser)
def refresh_access(req: schemas.TokenRefreshRequest, db: Session = Depends(get_db)):
    payload = tiktok_client.refresh_token(req.refresh_token)
    token_data = tiktok_client.parse_token_payload(payload)
    account = db.query(models.TikTokAccount).filter(models.TikTokAccount.refresh_token == req.refresh_token).first()
    if not account:
        raise HTTPException(status_code=404, detail="Account not found for provided token")

    account.access_token = token_data["access_token"]
    account.refresh_token = token_data["refresh_token"]
    account.token_expires_at = token_data["token_expires_at"]
    account.refresh_expires_at = token_data["refresh_expires_at"]
    db.commit()

    return schemas.TikTokUser(
        external_user_id=account.external_user_id,
        display_name=account.display_name,
        avatar_url=account.avatar_url,
    )
