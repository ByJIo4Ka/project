import json
import pymysql
from fastapi import HTTPException, status

from domain.resumes.schemas import ResumeCreate, ResumeUpdate


class ResumeService:
    def __init__(self, conn: pymysql.Connection):
        self.conn = conn

    @staticmethod
    def _deserialize(row: dict) -> dict:
        if isinstance(row.get("work_experience"), str):
            row["work_experience"] = json.loads(row["work_experience"])
        if isinstance(row.get("skills"), str):
            row["skills"] = json.loads(row["skills"])
        return row

    def create_resume(self, user_id: int, data: ResumeCreate) -> dict:
        work_exp_json = json.dumps(
            [item.model_dump() for item in data.work_experience],
            ensure_ascii=False,
        )
        skills_json = json.dumps(data.skills, ensure_ascii=False)

        cursor = self.conn.cursor(pymysql.cursors.DictCursor)
        try:
            cursor.execute(
                """
                INSERT INTO resumes (user_id, full_name, phone, email, work_experience, skills)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (user_id, data.full_name, data.phone, str(data.email), work_exp_json, skills_json),
            )
            resume_id = cursor.lastrowid
            self.conn.commit()
        finally:
            cursor.close()

        return self.get_resume_by_id(resume_id)

    def get_all_resumes(self) -> list[dict]:
        cursor = self.conn.cursor(pymysql.cursors.DictCursor)
        try:
            cursor.execute(
                """
                SELECT resume_id, user_id, full_name, phone, email, work_experience, skills
                FROM resumes
                ORDER BY resume_id DESC
                """
            )
            rows = cursor.fetchall()
        finally:
            cursor.close()

        return [self._deserialize(row) for row in rows]

    def get_resume_by_id(self, resume_id: int) -> dict:
        cursor = self.conn.cursor(pymysql.cursors.DictCursor)
        try:
            cursor.execute(
                """
                SELECT resume_id, user_id, full_name, phone, email, work_experience, skills
                FROM resumes
                WHERE resume_id = %s
                """,
                (resume_id,),
            )
            row = cursor.fetchone()
        finally:
            cursor.close()

        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Резюме не найдено")
        return self._deserialize(row)

    def ensure_owner(self, resume_id: int, current_user_id: int) -> dict:
        resume = self.get_resume_by_id(resume_id)
        if resume["user_id"] != current_user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Доступ запрещён: резюме принадлежит другому пользователю",
            )
        return resume

    def update_resume(self, resume_id: int, current_user_id: int, data: ResumeUpdate) -> dict:
        existing = self.ensure_owner(resume_id, current_user_id)

        full_name = data.full_name if data.full_name is not None else existing["full_name"]
        phone = data.phone if data.phone is not None else existing["phone"]
        email = str(data.email) if data.email is not None else existing["email"]
        work_experience = (
            [item.model_dump() for item in data.work_experience]
            if data.work_experience is not None
            else existing["work_experience"]
        )
        skills = data.skills if data.skills is not None else existing["skills"]

        cursor = self.conn.cursor(pymysql.cursors.DictCursor)
        try:
            cursor.execute(
                """
                UPDATE resumes
                SET full_name = %s,
                    phone = %s,
                    email = %s,
                    work_experience = %s,
                    skills = %s
                WHERE resume_id = %s AND user_id = %s
                """,
                (
                    full_name,
                    phone,
                    email,
                    json.dumps(work_experience, ensure_ascii=False),
                    json.dumps(skills, ensure_ascii=False),
                    resume_id,
                    current_user_id,
                ),
            )
            self.conn.commit()
        finally:
            cursor.close()

        return self.get_resume_by_id(resume_id)

    def delete_resume(self, resume_id: int, current_user_id: int) -> dict:
        self.ensure_owner(resume_id, current_user_id)

        cursor = self.conn.cursor(pymysql.cursors.DictCursor)
        try:
            cursor.execute(
                "DELETE FROM resumes WHERE resume_id = %s AND user_id = %s",
                (resume_id, current_user_id),
            )
            self.conn.commit()
        finally:
            cursor.close()

        return {"detail": "Резюме удалено", "resume_id": resume_id}