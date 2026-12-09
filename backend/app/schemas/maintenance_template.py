from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class MaintenanceTemplateWorkInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    component_id: Optional[int] = Field(None, ge=1)
    component_template_key: Optional[str] = Field(None, max_length=40)
    title: str = Field(..., min_length=1, max_length=120)
    category: str = Field("other", min_length=1, max_length=32)
    kind: Literal["replace", "inspect", "adjust", "repair", "other"] = "other"
    sort_order: int = Field(0, ge=0)


class MaintenanceTemplateCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    motorcycle_id: Optional[int] = Field(None, ge=1)
    title: str = Field(..., min_length=1, max_length=120)
    description: Optional[str] = None
    works: list[MaintenanceTemplateWorkInput] = Field(..., min_length=1)


class MaintenanceTemplateUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: Optional[str] = Field(None, min_length=1, max_length=120)
    description: Optional[str] = None
    works: Optional[list[MaintenanceTemplateWorkInput]] = None

    def updates(self):
        return self.model_dump(exclude_unset=True)


class MaintenanceTemplateApply(BaseModel):
    motorcycle_id: int = Field(..., ge=1)
    title: Optional[str] = Field(None, max_length=120)
    planned_date: Optional[str] = None
    planned_mileage: Optional[int] = Field(None, ge=0, le=1_000_000)
    comment: Optional[str] = None
