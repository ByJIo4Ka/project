from typing import Optional
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, Field
from pymysql import Connection
from application.services.vacancy_services import VacancyService
from application.services.resume_services import ResumeService
from infrastructure.db.mySQL import mysql_conn
from interfaces.api.user_deps import require_permission, get_current_user_id
from domain.roles.permissions import Permissions

router = APIRouter(prefix="/vacancies", tags=["vacancies"])


class VacancyCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    topic: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    salary: Optional[float] = Field(default=None, gt=0)


class VacancyUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    topic: Optional[str] = Field(default=None, min_length=1, max_length=100)
    description: Optional[str] = None
    salary: Optional[float] = Field(default=None, gt=0)
    is_archived: Optional[int] = Field(default=None, ge=0, le=1)


class VacancyRespond(BaseModel):
    resume_id: int = Field(..., gt=0)


@router.get("/get_vacancies")
async def get_vacancies(
    topic: Optional[str] = Query(default=None),
    include_archived: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
    conn: Connection = Depends(mysql_conn),
):
    return VacancyService(conn).get_vacancies(
        topic=topic,
        include_archived=include_archived,
        page=page,
        limit=limit,
    )


@router.post("/create_vacancy")
async def create_vacancy(
    vacancy: VacancyCreate,
    creator_id: int = Depends(require_permission(Permissions.VacancyCreate)),
    conn: Connection = Depends(mysql_conn),
):
    created = VacancyService(conn).create_vacancy(
        vacancy.title,
        vacancy.topic,
        creator_id,
        vacancy.description,
        vacancy.salary,
    )
    if created is None:
        raise HTTPException(status_code=500, detail="Failed to create vacancy")
    return created


@router.post("/respond/{vacancy_id}")
async def respond_to_vacancy(
    vacancy_id: int,
    payload: VacancyRespond,
    applicant_user_id: int = Depends(get_current_user_id),
    conn: Connection = Depends(mysql_conn),
):
    ResumeService(conn).ensure_owner(payload.resume_id, applicant_user_id)
    result = VacancyService(conn).respond_to_vacancy(
        vacancy_id,
        applicant_user_id,
        payload.resume_id,
    )
    if result is None:
        raise HTTPException(status_code=404, detail="Vacancy not found or archived")
    return result


@router.put(
    "/update_vacancy/{vacancy_id}",
    dependencies=[Depends(require_permission(Permissions.VacancyUpdate))],
)
async def update_vacancy_put(
    vacancy_id: int,
    vacancy: VacancyCreate,
    conn: Connection = Depends(mysql_conn),
):
    updated = VacancyService(conn).update_vacancy(vacancy_id, vacancy.model_dump())
    if updated is None:
        raise HTTPException(status_code=404, detail="Vacancy not found")
    return updated


@router.patch(
    "/update_vacancy/{vacancy_id}",
    dependencies=[Depends(require_permission(Permissions.VacancyUpdate))],
)
async def update_vacancy_patch(
    vacancy_id: int,
    vacancy: VacancyUpdate,
    conn: Connection = Depends(mysql_conn),
):
    updated = VacancyService(conn).update_vacancy(
        vacancy_id,
        vacancy.model_dump(exclude_unset=True),
    )
    if updated is None:
        raise HTTPException(status_code=404, detail="Vacancy not found")
    return updated


@router.patch(
    "/archive_vacancy/{vacancy_id}",
    dependencies=[Depends(require_permission(Permissions.VacancyDelete))],
)
async def archive_vacancy(
    vacancy_id: int,
    conn: Connection = Depends(mysql_conn),
):
    archived = VacancyService(conn).archive_vacancy(vacancy_id)
    if archived is None:
        raise HTTPException(status_code=404, detail="Vacancy not found")
    return {"detail": f"Vacancy {vacancy_id} moved to archive", "vacancy": archived}


@router.delete(
    "/delete_vacancy/{vacancy_id}",
    dependencies=[Depends(require_permission(Permissions.VacancyDelete))],
)
async def delete_vacancy(
    vacancy_id: int,
    conn: Connection = Depends(mysql_conn),
):
    if not VacancyService(conn).delete_vacancy(vacancy_id):
        raise HTTPException(status_code=404, detail="Vacancy not found")
    return {"detail": f"Vacancy {vacancy_id} successfully deleted"}