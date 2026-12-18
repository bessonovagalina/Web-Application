"""Request and response schemas for the study planner."""
from datetime import date
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
PositiveInt = Annotated[int, Field(strict=True, gt=0)]


class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CourseInput(InputModel):
    title: Title
    description: str = Field(default="", max_length=1000)


class ModuleInput(InputModel):
    course_id: PositiveInt
    title: Title
    position: PositiveInt


class AssignmentInput(InputModel):
    module_id: PositiveInt
    title: Title
    due_date: date
    completed: bool = Field(default=False, strict=True)


class Course(CourseInput):
    id: int


class Module(ModuleInput):
    id: int


class Assignment(AssignmentInput):
    id: int
