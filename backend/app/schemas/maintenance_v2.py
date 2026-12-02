from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

WorkKind = Literal["replace", "inspect", "adjust", "repair", "other"]
ScheduleMode = Literal["inherit", "custom"]


class MaintenanceWorkInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    id: Optional[int] = Field(None, ge=1)
    component_id: Optional[int] = Field(None, ge=1)
    title: str = Field(..., min_length=1, max_length=120)
    category: str = Field("other", min_length=1, max_length=32)
    kind: WorkKind = "other"
    schedule_mode: ScheduleMode = "inherit"
    planned_date: Optional[str] = None
    planned_mileage: Optional[int] = Field(None, ge=0, le=1_000_000)
    completed_date: Optional[str] = None
    completed_mileage: Optional[int] = Field(None, ge=0, le=1_000_000)
    component_sync: Optional[Literal["confirm", "skip"]] = None
    repeat_enabled: bool = False
    repeat_interval_km: Optional[int] = Field(None, gt=0, le=1_000_000)
    repeat_interval_days: Optional[int] = Field(None, gt=0, le=36500)
    cost: int = Field(0, ge=0)
    note: Optional[str] = None

    @model_validator(mode="after")
    def validate_repeat(self):
        if self.repeat_enabled and self.repeat_interval_km is None and self.repeat_interval_days is None:
            raise ValueError("Для повторения укажите интервал по пробегу или времени")
        return self


class MaintenanceRecordCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    motorcycle_id: int = Field(..., ge=1)
    title: str = Field(..., min_length=1, max_length=120)
    status: Literal["planned", "completed"] = "planned"
    planned_date: Optional[str] = None
    planned_mileage: Optional[int] = Field(None, ge=0, le=1_000_000)
    comment: Optional[str] = None
    template_id: Optional[int] = Field(None, ge=1)
    works: list[MaintenanceWorkInput] = Field(..., min_length=1)


class MaintenanceRecordUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: Optional[str] = Field(None, min_length=1, max_length=120)
    planned_date: Optional[str] = None
    planned_mileage: Optional[int] = Field(None, ge=0, le=1_000_000)
    comment: Optional[str] = None
    works: Optional[list[MaintenanceWorkInput]] = None

    def updates(self):
        return self.model_dump(exclude_unset=True)


class MaintenanceWorkCompletion(BaseModel):
    completed_date: str
    completed_mileage: Optional[int] = Field(None, ge=0, le=1_000_000)
    cost: Optional[int] = Field(None, ge=0)
    component_sync: Optional[Literal["confirm", "skip"]] = None


class MaintenanceRecordRepeat(BaseModel):
    title: Optional[str] = Field(None, max_length=120)
    planned_date: Optional[str] = None
    planned_mileage: Optional[int] = Field(None, ge=0, le=1_000_000)
    comment: Optional[str] = None
    work_ids: Optional[list[int]] = None


class MaintenanceCompletedWorkUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(..., min_length=1, max_length=120)
    component_id: Optional[int] = Field(None, ge=1)
    kind: WorkKind = "other"
    completed_date: str
    completed_mileage: Optional[int] = Field(None, ge=0, le=1_000_000)
    cost: int = Field(0, ge=0)
    note: Optional[str] = None
