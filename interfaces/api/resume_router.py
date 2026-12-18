from fastapi import APIRouter, Depends, status
from pymysql import Connection

from application.services.resume_services import ResumeService
from domain.resumes.schemas import ResumeCreate, ResumeResponse, ResumeUpdate
from infrastructure.db.mySQL import mysql_conn
from interfaces.api.user_deps import get_current_user_id

router = APIRouter(prefix="/resume", tags=["resume"])


@router.post("", response_model=ResumeResponse, status_code=status.HTTP_201_CREATED)
async def create_resume(
    payload: ResumeCreate,
    current_user_id: int = Depends(get_current_user_id),
    conn: Connection = Depends(mysql_conn),
):
    return ResumeService(conn).create_resume(current_user_id, payload)


@router.get("", response_model=list[ResumeResponse])
async def get_all_resumes(
    current_user_id: int = Depends(get_current_user_id),
    conn: Connection = Depends(mysql_conn),
):
    return ResumeService(conn).get_all_resumes()


@router.get("/{resume_id}", response_model=ResumeResponse)
async def get_resume_by_id(
    resume_id: int,
    conn: Connection = Depends(mysql_conn),
):
    return ResumeService(conn).get_resume_by_id(resume_id)


@router.put("/{resume_id}", response_model=ResumeResponse)
async def update_resume(
    resume_id: int,
    payload: ResumeUpdate,
    current_user_id: int = Depends(get_current_user_id),
    conn: Connection = Depends(mysql_conn),
):
    return ResumeService(conn).update_resume(resume_id, current_user_id, payload)


@router.delete("/{resume_id}")
async def delete_resume(
    resume_id: int,
    current_user_id: int = Depends(get_current_user_id),
    conn: Connection = Depends(mysql_conn),
):
    return ResumeService(conn).delete_resume(resume_id, current_user_id)