from typing import Optional
import pymysql
from pymysql import Connection


class GroupService:
    def __init__(self, conn: Connection):
        self.connection = conn

    def get_all_groups(self) -> list:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute("SELECT id, name, description FROM `groups` ORDER BY id ASC")
        groups = cursor.fetchall()
        cursor.close()
        return list(groups)

    def get_group_by_id(self, group_id: int) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute(
            "SELECT id, name, description FROM `groups` WHERE id = %s",
            (group_id,),
        )
        group = cursor.fetchone()
        if not group:
            cursor.close()
            return None
        cursor.execute(
            "SELECT user_id FROM user_groups WHERE group_id = %s ORDER BY user_id ASC",
            (group_id,),
        )
        rows = cursor.fetchall()
        cursor.close()
        group["user_id"] = [row["user_id"] for row in rows]
        return group

    def export_group_users(self, group_id: int) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute("SELECT id FROM `groups` WHERE id = %s", (group_id,))
        if not cursor.fetchone():
            cursor.close()
            return None

        cursor.execute(
            """
            SELECT 
                u.user_id,
                u.user_first_name,
                u.user_last_name,
                u.user_login,
                u.user_email
            FROM users u
            JOIN user_groups ug ON u.user_id = ug.user_id
            WHERE ug.group_id = %s
            ORDER BY u.user_id ASC
            """,
            (group_id,),
        )
        users = list(cursor.fetchall())
        cursor.close()
        return {"users": users}

    def create_group(self, name: str, description: Optional[str] = None) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute(
            "INSERT INTO `groups` (name, description) VALUES (%s, %s)",
            (name, description),
        )
        self.connection.commit()
        new_id = cursor.lastrowid
        cursor.close()
        return self.get_group_by_id(new_id)

    def update_group(
        self,
        group_id: int,
        name: str,
        description: Optional[str] = None,
    ) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute(
            "UPDATE `groups` SET name = %s, description = %s WHERE id = %s",
            (name, description, group_id),
        )
        self.connection.commit()
        cursor.close()
        return self.get_group_by_id(group_id)

    def update_group_users(self, group_id: int, user_ids: list[int]) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute("SELECT id FROM `groups` WHERE id = %s", (group_id,))
        if not cursor.fetchone():
            cursor.close()
            return None
        cursor.execute("DELETE FROM user_groups WHERE group_id = %s", (group_id,))
        for user_id in dict.fromkeys(user_ids):
            cursor.execute(
                "INSERT INTO user_groups (group_id, user_id) VALUES (%s, %s)",
                (group_id, user_id),
            )
        self.connection.commit()
        cursor.close()
        return self.get_group_by_id(group_id)

    def delete_group(self, group_id: int) -> bool:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute("DELETE FROM user_groups WHERE group_id = %s", (group_id,))
        cursor.execute("DELETE FROM `groups` WHERE id = %s", (group_id,))
        self.connection.commit()
        deleted = cursor.rowcount > 0
        cursor.close()
        return deleted
