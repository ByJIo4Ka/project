from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from pymysql import Connection

from application.services.file_services import FileService
from infrastructure.db.mySQL import mysql_conn
from interfaces.api.user_deps import get_current_user_id

router = APIRouter(prefix="/files", tags=["files"])


@router.get("/my_files", summary="Список файлов текущего пользователя")
async def get_my_files(
    user_id: int = Depends(get_current_user_id),
    conn: Connection = Depends(mysql_conn),
):
    files = FileService(conn).get_files_by_user(user_id)
    return {"files": files}


@router.post("/upload", summary="Загрузить файл")
async def upload_file(
    file: UploadFile = File(...),
    user_id: int = Depends(get_current_user_id),
    conn: Connection = Depends(mysql_conn),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Файл не выбран")

    saved = FileService(conn).save_user_file(user_id, file)
    return saved
