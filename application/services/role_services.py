from typing import Optional
import pymysql
from pymysql import Connection


class RoleService:
    def __init__(self, conn: Connection):
        self.connection = conn

    def get_role_by_id(self, role_id: int) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute("SELECT * FROM roles WHERE role_id = %s", (role_id,))
        role = cursor.fetchone()
        cursor.close()
        return role

    def get_all_roles(self) -> list:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute("SELECT * FROM roles ORDER BY role_id ASC")
        roles = cursor.fetchall()
        cursor.close()
        return list(roles)

    def create_role(self, role_name: str) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute("INSERT INTO roles (role_name) VALUES (%s)", (role_name,))
        self.connection.commit()
        new_id = cursor.lastrowid
        cursor.close()
        return self.get_role_by_id(new_id)

    def update_role(self, role_id: int, role_name: str) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute("UPDATE roles SET role_name = %s WHERE role_id = %s", (role_name, role_id))
        self.connection.commit()
        cursor.close()
        return self.get_role_by_id(role_id)

    def delete_role(self, role_id: int) -> bool:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute("DELETE FROM roles WHERE role_id = %s", (role_id,))
        self.connection.commit()
        deleted = cursor.rowcount > 0
        cursor.close()
        return deleted

    def assign_role_to_user(self, user_id: int, role_id: int) -> bool:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute(
            "INSERT IGNORE INTO user_roles (user_id, role_id) VALUES (%s, %s)",
            (user_id, role_id)
        )
        self.connection.commit()
        cursor.close()
        return True

    def user_has_role(self, user_id: int, role_name: str) -> bool:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute(
            """
            SELECT 1
            FROM user_roles ur
            INNER JOIN roles r ON ur.role_id = r.role_id
            WHERE ur.user_id = %s AND r.role_name = %s
            LIMIT 1
            """,
            (user_id, role_name)
        )
        exists = cursor.fetchone() is not None
        cursor.close()
        return exists

    def user_has_any_role_id(self, user_id: int, role_ids: list[int]) -> bool:
        if not role_ids:
            return False
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        placeholders = ", ".join(["%s"] * len(role_ids))
        sql = f"""
            SELECT 1
            FROM user_roles
            WHERE user_id = %s AND role_id IN ({placeholders})
            LIMIT 1
        """
        cursor.execute(sql, [user_id, *role_ids])
        exists = cursor.fetchone() is not None
        cursor.close()
        return exists

    def user_has_any_permission(self, user_id: int, permission_names: list[str]) -> bool:
        if not permission_names:
            return False
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        placeholders = ", ".join(["%s"] * len(permission_names))
        sql = f"""
            SELECT 1
            FROM user_roles ur
            INNER JOIN role_permissions rp ON ur.role_id = rp.role_id
            INNER JOIN permission p ON rp.permission_id = p.permission_id
            WHERE ur.user_id = %s AND p.permission_name IN ({placeholders})
            LIMIT 1
        """
        cursor.execute(sql, [user_id, *permission_names])
        exists = cursor.fetchone() is not None
        cursor.close()
        return exists
