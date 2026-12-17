from typing import Optional
import pymysql
from pymysql import Connection

from infrastructure.mail.email_service import send_vacancy_response_email


class VacancyService:
    def __init__(self, conn: Connection):
        self.connection = conn

    def get_vacancy_by_id(self, vacancy_id: int) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute("SELECT * FROM vacancies WHERE vacancy_id = %s", (vacancy_id,))
        row = cursor.fetchone()
        cursor.close()
        return row

    def get_vacancies(
        self,
        topic: Optional[str] = None,
        include_archived: bool = False,
        page: int = 1,
        limit: int = 10
    ) -> dict:
        conditions = []
        params: list = []

        if not include_archived:
            conditions.append("is_archived = 0")

        if topic:
            conditions.append("LOWER(topic) = LOWER(%s)")
            params.append(topic.strip())

        where_sql = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        offset = (page - 1) * limit

        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute(f"SELECT COUNT(*) AS total FROM vacancies {where_sql}", params)
        count_row = cursor.fetchone()
        total = count_row["total"] if count_row else 0

        cursor.execute(
            f"""
            SELECT *
            FROM vacancies
            {where_sql}
            ORDER BY vacancy_id DESC
            LIMIT %s OFFSET %s
            """,
            [*params, limit, offset]
        )
        items = list(cursor.fetchall())
        cursor.close()

        return {
            "vacancies": items,
            "page": page,
            "limit": limit,
            "total": total,
            "total_pages": (total + limit - 1) // limit if total > 0 else 0
        }

    def create_vacancy(
        self,
        title: str,
        topic: str,
        created_by_user_id: int,
        description: Optional[str] = None,
        salary: Optional[float] = None
    ) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute(
            """
            INSERT INTO vacancies (title, topic, description, salary, created_by_user_id)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (title, topic, description, salary, created_by_user_id)
        )
        self.connection.commit()
        new_id = cursor.lastrowid
        cursor.close()
        return self.get_vacancy_by_id(new_id)

    def update_vacancy(self, vacancy_id: int, fields: dict) -> Optional[dict]:
        existing = self.get_vacancy_by_id(vacancy_id)
        if existing is None:
            return None

        if not fields:
            return existing

        allowed_columns = {"title", "topic", "description", "salary", "is_archived"}
        updates = []
        params = []
        for key, value in fields.items():
            if key in allowed_columns:
                updates.append(f"{key} = %s")
                params.append(value)

        if not updates:
            return existing

        params.append(vacancy_id)
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute(
            f"UPDATE vacancies SET {', '.join(updates)} WHERE vacancy_id = %s",
            params
        )
        self.connection.commit()
        cursor.close()
        return self.get_vacancy_by_id(vacancy_id)

    def archive_vacancy(self, vacancy_id: int) -> Optional[dict]:
        return self.update_vacancy(vacancy_id, {"is_archived": 1})

    def delete_vacancy(self, vacancy_id: int) -> bool:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute("DELETE FROM vacancies WHERE vacancy_id = %s", (vacancy_id,))
        self.connection.commit()
        deleted = cursor.rowcount > 0
        cursor.close()
        return deleted

    def respond_to_vacancy(self, vacancy_id: int, applicant_user_id: int) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute(
            """
            SELECT v.vacancy_id, v.title, v.is_archived, u.user_email AS creator_email
            FROM vacancies v
            LEFT JOIN users u ON v.created_by_user_id = u.user_id
            WHERE v.vacancy_id = %s
            LIMIT 1
            """,
            (vacancy_id,)
        )
        vacancy = cursor.fetchone()
        if vacancy is None or vacancy["is_archived"] == 1:
            cursor.close()
            return None

        cursor.execute(
            "SELECT user_id, user_login FROM users WHERE user_id = %s LIMIT 1",
            (applicant_user_id,)
        )
        applicant = cursor.fetchone()
        if applicant is None:
            cursor.close()
            return None

        cursor.execute(
            """
            INSERT IGNORE INTO vacancy_responses (vacancy_id, user_id)
            VALUES (%s, %s)
            """,
            (vacancy_id, applicant_user_id)
        )
        self.connection.commit()
        cursor.close()

        email_sent = False
        email_error = None
        creator_email = vacancy.get("creator_email")
        if creator_email:
            try:
                email_sent = send_vacancy_response_email(
                    recipient_email=creator_email,
                    vacancy_title=vacancy["title"],
                    applicant_id=applicant["user_id"],
                    applicant_login=applicant["user_login"]
                )
            except Exception as exc:
                email_error = str(exc)

        return {
            "vacancy_id": vacancy_id,
            "applicant_id": applicant["user_id"],
            "applicant_login": applicant["user_login"],
            "notified_email": creator_email,
            "email_sent": email_sent,
            "email_error": email_error
        }
