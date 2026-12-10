from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from pymysql import Connection

from application.services.role_services import RoleService
from infrastructure.db.mySQL import mysql_conn
from interfaces.api.user_deps import require_permission
from domain.roles.permissions import Permissions

router = APIRouter(prefix="/roles", tags=["roles"])


class RoleCreate(BaseModel):
    role_name: str


class RoleUpdate(BaseModel):
    role_name: str


class UserRoleAssign(BaseModel):
    user_id: int
    role_id: int


@router.get(
    "/get_roles",
    summary="Получение всех ролей",
    dependencies=[Depends(require_permission(Permissions.RoleRead))]
)
async def get_roles(conn: Connection = Depends(mysql_conn)):
    return {"roles": RoleService(conn).get_all_roles()}


@router.post(
    "/create_role",
    summary="Создание роли",
    dependencies=[Depends(require_permission(Permissions.RoleCreate))]
)
async def create_role(role: RoleCreate, conn: Connection = Depends(mysql_conn)):
    created = RoleService(conn).create_role(role.role_name)
    if created is None:
        raise HTTPException(status_code=500, detail="Failed to create role")
    return created


@router.put(
    "/{role_id}",
    summary="Обновление роли",
    dependencies=[Depends(require_permission(Permissions.RoleUpdate))]
)
async def update_role(role_id: int, role: RoleUpdate, conn: Connection = Depends(mysql_conn)):
    updated = RoleService(conn).update_role(role_id, role.role_name)
    if updated is None:
        raise HTTPException(status_code=404, detail="Role not found")
    return updated


@router.delete(
    "/{role_id}",
    summary="Удаление роли",
    dependencies=[Depends(require_permission(Permissions.RoleDelete))]
)
async def delete_role(role_id: int, conn: Connection = Depends(mysql_conn)):
    if not RoleService(conn).delete_role(role_id):
        raise HTTPException(status_code=404, detail="Role not found")
    return {"detail": f"Role {role_id} successfully deleted"}


@router.post(
    "/assign_role",
    summary="Присвоение роли пользователю",
    dependencies=[Depends(require_permission(Permissions.RoleAssign))]
)
async def assign_role(data: UserRoleAssign, conn: Connection = Depends(mysql_conn)):
    RoleService(conn).assign_role_to_user(data.user_id, data.role_id)
    return {"detail": f"Role {data.role_id} assigned to user {data.user_id}"}
