from fastapi import Cookie, HTTPException
import pymysql

from infrastructure.db.mySQL import get_async_conn
from application.services.session_service import SessionService
from application.services.role_services import RoleService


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


def require_role(role_name: str):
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
            if not RoleService(conn).user_has_role(user_id, role_name):
                raise HTTPException(status_code=403, detail="У вас нет доступа к этому ресурсу")

            return user_id

    return role_checker
