import json
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends, Response
from pydantic import BaseModel
from pymysql import Connection

from application.services.group_services import GroupService
from infrastructure.db.mySQL import mysql_conn

router = APIRouter(prefix="/groups", tags=["groups"])


class GroupCreate(BaseModel):
    name: str
    description: Optional[str] = None


class GroupUpdate(BaseModel):
    name: str
    description: Optional[str] = None


class GroupUsersUpdate(BaseModel):
    user_ids: list[int]


@router.get("/get_groups", summary="Получение всех групп")
async def get_groups(conn: Connection = Depends(mysql_conn)):
    return {"groups": GroupService(conn).get_all_groups()}


@router.get("/{group_id}", summary="Получение группы по id")
async def get_group_by_id(group_id: int, conn: Connection = Depends(mysql_conn)):
    group = GroupService(conn).get_group_by_id(group_id)
    if group is None:
        raise HTTPException(status_code=404, detail="Group not found")
    return group


@router.get("/{group_id}/export", summary="Экспорт участников группы в JSON")
async def export_group_users(group_id: int, conn: Connection = Depends(mysql_conn)):
    data = GroupService(conn).export_group_users(group_id)
    if data is None:
        raise HTTPException(status_code=404, detail="Group not found")

    json_bytes = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
    return Response(
        content=json_bytes,
        media_type="application/json; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="group_{group_id}_users.json"'
        },
    )


@router.post("/create_group", summary="Создание группы")
async def create_group(group: GroupCreate, conn: Connection = Depends(mysql_conn)):
    created = GroupService(conn).create_group(group.name, group.description)
    if created is None:
        raise HTTPException(status_code=500, detail="Failed to create group")
    return created


@router.put("/{group_id}", summary="Обновление информации о группе")
async def update_group(group_id: int, group: GroupUpdate, conn: Connection = Depends(mysql_conn)):
    updated = GroupService(conn).update_group(group_id, group.name, group.description)
    if updated is None:
        raise HTTPException(status_code=404, detail="Group not found")
    return updated


@router.put("/{group_id}/users", summary="Обновление участников группы")
async def update_group_users(
    group_id: int,
    data: GroupUsersUpdate,
    conn: Connection = Depends(mysql_conn)
):
    updated = GroupService(conn).update_group_users(group_id, data.user_ids)
    if updated is None:
        raise HTTPException(status_code=404, detail="Group not found")
    return updated


@router.delete("/{group_id}", summary="Удаление группы")
async def delete_group(group_id: int, conn: Connection = Depends(mysql_conn)):
    if not GroupService(conn).delete_group(group_id):
        raise HTTPException(status_code=404, detail="Group not found")
    return {"detail": f"Group {group_id} successfully deleted"}
