from fastapi import Cookie, HTTPException
import pymysql

from infrastructure.db.mySQL import get_async_conn
from application.services.session_service import SessionService
from application.services.role_services import RoleService
from domain.user.roles import UserRoles
from domain.roles.permissions import Permissions

def get_current_user_id(session_id: str | None = Cookie(default=None, alias="session_id")) -> int:
    if session_id is None:
        raise HTTPException(status_code=401, detail="Пользователь не авторизован")

    with get_async_conn() as conn:
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute(
            "SELECT user_id FROM users_sessions WHERE user_session_id = %s AND now() < expires_at LIMIT 1",
            (session_id,),
        )
        session = cursor.fetchone()
        cursor.close()
        if not session:
            raise HTTPException(status_code=401, detail="Пользователь не авторизован или сессия истекла")
        return session["user_id"]

def check_session(session_id: str | None = Cookie(default=None, alias="session_id")) -> str:
    if session_id is None:
        raise HTTPException(status_code=401, detail="user is not logged in")

    with get_async_conn() as conn:
        if SessionService(conn).check_session(session_id):
            return session_id
        else:
            raise HTTPException(status_code=401, detail="invalid session_id")

def require_role(*allowed_roles: UserRoles):
    def role_checker(session_id: str | None = Cookie(default=None, alias="session_id")) -> int:
        if session_id is None:
            raise HTTPException(status_code=401, detail="user is not logged in")

        with get_async_conn() as conn:
            cursor = conn.cursor(pymysql.cursors.DictCursor)
            cursor.execute(
                "SELECT user_id FROM users_sessions WHERE user_session_id = %s AND now() < expires_at LIMIT 1",
                (session_id,),
            )
            session = cursor.fetchone()
            cursor.close()

            if not session:
                raise HTTPException(status_code=401, detail="invalid session_id")

            user_id = session["user_id"]
            role_ids = [role.value for role in allowed_roles]

            if not RoleService(conn).user_has_any_role_id(user_id, role_ids):
                raise HTTPException(status_code=403, detail="У вас нет доступа к этому ресурсу")

            return user_id

    return role_checker

def require_permission(*allowed_permissions: Permissions):
    def permission_checker(session_id: str | None = Cookie(default=None, alias="session_id")) -> int:
        if session_id is None:
            raise HTTPException(status_code=401, detail="user is not logged in")

        with get_async_conn() as conn:
            cursor = conn.cursor(pymysql.cursors.DictCursor)
            cursor.execute(
                "SELECT user_id FROM users_sessions WHERE user_session_id = %s AND now() < expires_at LIMIT 1",
                (session_id,),
            )
            session = cursor.fetchone()
            cursor.close()

            if not session:
                raise HTTPException(status_code=401, detail="invalid session_id")

            user_id = session["user_id"]
            permission_names = [perm.value for perm in allowed_permissions]

            if not RoleService(conn).user_has_any_permission(user_id, permission_names):
                raise HTTPException(status_code=403, detail="Недостаточно прав (permission) для выполнения действия")

            return user_id

    return permission_checker
