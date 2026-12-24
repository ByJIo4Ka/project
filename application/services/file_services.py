import os
import shutil
import uuid
from typing import Optional
import pymysql
from pymysql import Connection
from fastapi import UploadFile


class FileService:
    def __init__(self, conn: Connection):
        self.connection = conn
        self.upload_dir = "uploads"
        os.makedirs(self.upload_dir, exist_ok=True)

    def save_user_file(self, user_id: int, file: UploadFile) -> Optional[dict]:
        unique_name = f"{uuid.uuid4().hex}_{file.filename}"
        physical_path = os.path.join(self.upload_dir, unique_name).replace("\\", "/")

        with open(physical_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute(
            "INSERT INTO user_files (file_name, file_path, user_id) VALUES (%s, %s, %s)",
            (file.filename, physical_path, user_id),
        )
        self.connection.commit()
        new_id = cursor.lastrowid
        cursor.close()

        return self.get_file_by_id(new_id)

    def get_file_by_id(self, file_id: int) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute("SELECT * FROM user_files WHERE id = %s", (file_id,))
        row = cursor.fetchone()
        cursor.close()
        return row

    def get_files_by_user(self, user_id: int) -> list:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute(
            "SELECT * FROM user_files WHERE user_id = %s ORDER BY id ASC",
            (user_id,),
        )
        rows = cursor.fetchall()
        cursor.close()
        return list(rows)

    def create_download_link(self, file_id: int, user_id: int, is_one_time: bool) -> Optional[str]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute(
            "SELECT id FROM user_files WHERE id = %s AND user_id = %s",
            (file_id, user_id),
        )
        if not cursor.fetchone():
            cursor.close()
            return None

        link_uuid = str(uuid.uuid4())
        cursor.execute(
            "INSERT INTO file_links (link_uuid, file_id, is_one_time, downloads_count) VALUES (%s, %s, %s, 0)",
            (link_uuid, file_id, int(is_one_time)),
        )
        self.connection.commit()
        cursor.close()
        return link_uuid

    def use_download_link(self, link_uuid: str) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute(
            """
            SELECT
                fl.id AS link_id,
                fl.is_one_time,
                fl.downloads_count,
                uf.file_name,
                uf.file_path
            FROM file_links fl
            INNER JOIN user_files uf ON fl.file_id = uf.id
            WHERE fl.link_uuid = %s
            """,
            (link_uuid,),
        )
        link = cursor.fetchone()
        if not link:
            cursor.close()
            return None

        if link["is_one_time"] and link["downloads_count"] >= 1:
            cursor.close()
            return None

        cursor.execute(
            "UPDATE file_links SET downloads_count = downloads_count + 1 WHERE id = %s",
            (link["link_id"],),
        )
        self.connection.commit()
        cursor.close()
        return link
