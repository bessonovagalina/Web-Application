"""Pydantic validation schemas (unknown request fields are rejected)."""
from datetime import date
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

Username = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3,
                                            max_length=30, pattern=r"^[a-zA-Z0-9_]+$")]
Password = Annotated[str, StringConstraints(min_length=8, max_length=128)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
PositiveInt = Annotated[int, Field(strict=True, gt=0)]
TagName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
DisplayName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Credentials(Input):
    username: Username
    password: Password


class UserUpdate(Input):
    username: Username


class PasswordChange(Input):
    current_password: Password
    new_password: Password


class ProfileInput(Input):
    display_name: DisplayName
    bio: str = Field(default="", max_length=500)


class CourseInput(Input):
    title: Title
    description: str = Field(default="", max_length=500)
    is_public: bool = Field(default=False, strict=True)


class TagInput(Input):
    name: TagName


class TaskInput(Input):
    course_id: PositiveInt
    title: Title
    due_date: date
    completed: bool = Field(default=False, strict=True)
    tag_ids: list[PositiveInt] = Field(default_factory=list, max_length=100)

    @field_validator("tag_ids")
    @classmethod
    def unique_tags(cls, value):
        if len(value) != len(set(value)):
            raise ValueError("tag_ids must be unique")
        return value


class CoursePatch(Input):
    title: Title | None = None
    description: Annotated[str, Field(max_length=500)] | None = None
    is_public: Annotated[bool, Field(strict=True)] | None = None


class TaskPatch(Input):
    title: Title | None = None
    course_id: PositiveInt | None = None
    due_date: date | None = None
    completed: Annotated[bool, Field(strict=True)] | None = None
    tag_ids: list[PositiveInt] | None = Field(default=None, max_length=100)


class TagPatch(Input):
    name: TagName | None = None


class ProfilePatch(Input):
    display_name: DisplayName | None = None
    bio: Annotated[str, Field(max_length=500)] | None = None
