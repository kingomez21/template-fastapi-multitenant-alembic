from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from api.schemas import UserCreate, UserOut, UserUpdate
from database.models import User
from dependencies.db import DbDep
from api.setup import USERS_PREFIX

router = APIRouter(prefix=USERS_PREFIX, tags=["users"])

@router.get("/", response_model=list[UserOut])
async def list_users(db: DbDep):
    result = await db.execute(select(User))
    return result.scalars().all()


@router.post("/", response_model=UserOut, status_code=201)
async def create_user(body: UserCreate, db: DbDep):
    user = User(name=body.name, email=body.email)
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@router.get("/{user_id}", response_model=UserOut)
async def get_user(user_id: int, db: DbDep):
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.patch("/{user_id}", response_model=UserOut)
async def update_user(user_id: int, body: UserUpdate, db: DbDep):
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    if body.name is not None:
        user.name = body.name
    if body.email is not None:
        user.email = body.email
    await db.commit()
    await db.refresh(user)
    return user


@router.delete("/{user_id}", status_code=204)
async def delete_user(user_id: int, db: DbDep):
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    await db.delete(user)
    await db.commit()
