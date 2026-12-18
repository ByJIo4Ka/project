from typing import Optional
import pymysql

from infrastructure.mail.email_service import send_vacancy_response_email


class VacancyService:
    def __init__(self, conn: pymysql.Connection):
        self.conn = conn

    def get_vacancies(
        self,
        topic: Optional[str] = None,
        include_archived: bool = False,
        page: int = 1,
        limit: int = 10,
    ) -> list[dict]:
        conditions = []
        params = []

        if not include_archived:
            conditions.append("is_archived = 0")
        if topic:
            conditions.append("topic = %s")
            params.append(topic)

        where_sql = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        offset = (page - 1) * limit

        cursor = self.conn.cursor(pymysql.cursors.DictCursor)
        try:
            cursor.execute(
                f"""
                SELECT vacancy_id, title, topic, description, salary,
                       created_by_user_id, is_archived, created_at, updated_at
                FROM vacancies
                {where_sql}
                ORDER BY vacancy_id DESC
                LIMIT %s OFFSET %s
                """,
                (*params, limit, offset),
            )
            return cursor.fetchall()
        finally:
            cursor.close()

    def create_vacancy(
        self,
        title: str,
        topic: str,
        creator_id: int,
        description: Optional[str] = None,
        salary: Optional[float] = None,
    ) -> Optional[dict]:
        cursor = self.conn.cursor(pymysql.cursors.DictCursor)
        try:
            cursor.execute(
                """
                INSERT INTO vacancies (title, topic, description, salary, created_by_user_id)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (title, topic, description, salary, creator_id),
            )
            vacancy_id = cursor.lastrowid
            self.conn.commit()
            cursor.execute("SELECT * FROM vacancies WHERE vacancy_id = %s", (vacancy_id,))
            return cursor.fetchone()
        finally:
            cursor.close()

    def respond_to_vacancy(
        self,
        vacancy_id: int,
        applicant_user_id: int,
        resume_id: int,
    ) -> Optional[dict]:
        cursor = self.conn.cursor(pymysql.cursors.DictCursor)
        try:
            cursor.execute(
                """
                SELECT v.vacancy_id, v.title, u.user_email AS recipient_email
                FROM vacancies v
                LEFT JOIN users u ON u.user_id = v.created_by_user_id
                WHERE v.vacancy_id = %s AND v.is_archived = 0
                """,
                (vacancy_id,),
            )
            vacancy = cursor.fetchone()
            if not vacancy:
                return None

            cursor.execute("SELECT user_login FROM users WHERE user_id = %s", (applicant_user_id,))
            applicant = cursor.fetchone()
            applicant_login = applicant["user_login"] if applicant else str(applicant_user_id)

            cursor.execute(
                """
                INSERT INTO vacancy_responses (vacancy_id, user_id, resume_id)
                VALUES (%s, %s, %s)
                """,
                (vacancy_id, applicant_user_id, resume_id),
            )
            response_id = cursor.lastrowid
            self.conn.commit()
        finally:
            cursor.close()

        email_sent = False
        if vacancy.get("recipient_email"):
            email_sent = send_vacancy_response_email(
                recipient_email=vacancy["recipient_email"],
                vacancy_title=vacancy["title"],
                applicant_id=applicant_user_id,
                applicant_login=applicant_login,
                resume_id=resume_id,
            )

        return {
            "response_id": response_id,
            "vacancy_id": vacancy_id,
            "user_id": applicant_user_id,
            "resume_id": resume_id,
            "resume_url": f"GET localhost:8000/resume/{resume_id}",
            "email_sent": email_sent,
        }

    def update_vacancy(self, vacancy_id: int, fields: dict) -> Optional[dict]:
        allowed = {"title", "topic", "description", "salary", "is_archived"}
        updates = {k: v for k, v in fields.items() if k in allowed}

        cursor = self.conn.cursor(pymysql.cursors.DictCursor)
        try:
            if updates:
                set_clause = ", ".join(f"{col} = %s" for col in updates)
                cursor.execute(
                    f"UPDATE vacancies SET {set_clause} WHERE vacancy_id = %s",
                    (*updates.values(), vacancy_id),
                )
                self.conn.commit()

            cursor.execute("SELECT * FROM vacancies WHERE vacancy_id = %s", (vacancy_id,))
            return cursor.fetchone()
        finally:
            cursor.close()

    def archive_vacancy(self, vacancy_id: int) -> Optional[dict]:
        return self.update_vacancy(vacancy_id, {"is_archived": 1})

    def delete_vacancy(self, vacancy_id: int) -> bool:
        cursor = self.conn.cursor()
        try:
            deleted = cursor.execute("DELETE FROM vacancies WHERE vacancy_id = %s", (vacancy_id,))
            self.conn.commit()
            return deleted > 0
        finally:
            cursor.close()