from pydantic import BaseModel, EmailStr, Field


class WorkExperienceItem(BaseModel):
    period: str = Field(..., min_length=1, max_length=100, examples=["2023-2026"])
    position: str = Field(..., min_length=1, max_length=150, examples=["Backend-разработчик"])
    responsibilities: str = Field(..., min_length=1, examples=["Разработка API на FastAPI и MySQL"])


class ResumeBase(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=255)
    phone: str = Field(..., min_length=5, max_length=50)
    email: EmailStr
    work_experience: list[WorkExperienceItem] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)


class ResumeCreate(ResumeBase):
    pass


class ResumeUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=255)
    phone: str | None = Field(default=None, min_length=5, max_length=50)
    email: EmailStr | None = None
    work_experience: list[WorkExperienceItem] | None = None
    skills: list[str] | None = None


class ResumeResponse(ResumeBase):
    resume_id: int
    user_id: int