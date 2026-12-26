"""Request and response shapes for subjects."""

from pydantic import BaseModel, ConfigDict

from app.schemas.common import Name, SubjectCode


class SubjectCreate(BaseModel):
    name: Name
    code: SubjectCode


class SubjectUpdate(BaseModel):
    """Only the fields that are sent are changed."""

    name: Name | None = None
    code: SubjectCode | None = None
    is_active: bool | None = None


class SubjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    code: str
    is_active: bool
