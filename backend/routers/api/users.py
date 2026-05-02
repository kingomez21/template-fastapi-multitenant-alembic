from fastapi import APIRouter, HTTPException

from dependencies.db import DbDep
from domain.users import services
from domain.users.schemas import UserCreate, UserOut, UserUpdate

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("/", response_model=list[UserOut])
async def list_users(db: DbDep):
    return await services.list_users(db)


@router.post("/", response_model=UserOut, status_code=201)
async def create_user(body: UserCreate, db: DbDep):
    return await services.create_user(db, body)


@router.get("/{user_id}", response_model=UserOut)
async def get_user(user_id: int, db: DbDep):
    user = await services.get_user(db, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.patch("/{user_id}", response_model=UserOut)
async def update_user(user_id: int, body: UserUpdate, db: DbDep):
    user = await services.update_user(db, user_id, body)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.delete("/{user_id}", status_code=204)
async def delete_user(user_id: int, db: DbDep):
    deleted = await services.delete_user(db, user_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="User not found")
