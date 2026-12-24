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
