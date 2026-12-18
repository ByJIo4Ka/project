import os
import smtplib
from email.message import EmailMessage


def send_vacancy_response_email(
    recipient_email: str,
    vacancy_title: str,
    applicant_id: int,
    applicant_login: str,
    resume_id: int,
) -> bool:
    smtp_host = os.getenv("SMTP_HOST", "smtp.yandex.ru")
    smtp_port = int(os.getenv("SMTP_PORT", "465"))
    smtp_user = os.getenv("SMTP_USER", "")
    smtp_password = os.getenv("SMTP_PASSWORD", "")

    msg = EmailMessage()
    msg["Subject"] = f"Новый отклик на вакансию: {vacancy_title}"
    msg["From"] = smtp_user or "noreply@example.com"
    msg["To"] = recipient_email
    msg.set_content(
        f"ID Пользователя: {applicant_id}\n"
        f"Логин: {applicant_login}\n"
        f"Резюме: GET localhost:8000/resume/{resume_id}"
    )

    if not smtp_user or not smtp_password:
        return False

    with smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=15) as server:
        server.login(smtp_user, smtp_password)
        server.send_message(msg)
    return True