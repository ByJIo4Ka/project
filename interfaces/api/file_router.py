import os
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Request
from fastapi.responses import FileResponse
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


@router.post("/{file_id}/one-time-link", summary="Создать одноразовую ссылку на скачивание")
async def create_one_time_link(
    file_id: int,
    request: Request,
    user_id: int = Depends(get_current_user_id),
    conn: Connection = Depends(mysql_conn),
):
    link_uuid = FileService(conn).create_download_link(file_id, user_id, is_one_time=True)
    if not link_uuid:
        raise HTTPException(status_code=404, detail="Файл не найден")

    base_url = str(request.base_url).rstrip("/")
    return {"url": f"{base_url}/api/files/download/{link_uuid}"}


@router.post("/{file_id}/permanent-link", summary="Создать постоянную ссылку на скачивание")
async def create_permanent_link(
    file_id: int,
    request: Request,
    user_id: int = Depends(get_current_user_id),
    conn: Connection = Depends(mysql_conn),
):
    link_uuid = FileService(conn).create_download_link(file_id, user_id, is_one_time=False)
    if not link_uuid:
        raise HTTPException(status_code=404, detail="Файл не найден")

    base_url = str(request.base_url).rstrip("/")
    return {"url": f"{base_url}/api/files/download/{link_uuid}"}


@router.get("/download/{link_uuid}", summary="Скачать файл по UUID ссылке")
async def download_file_by_uuid(
    link_uuid: str,
    conn: Connection = Depends(mysql_conn),
):
    link = FileService(conn).use_download_link(link_uuid)
    if not link:
        raise HTTPException(status_code=404, detail="Ссылка недействительна или уже использована")

    if not os.path.exists(link["file_path"]):
        raise HTTPException(status_code=404, detail="Физический файл не найден на сервере")

    return FileResponse(path=link["file_path"], filename=link["file_name"])
