"""Study Planner REST API (FastAPI + SQLite)."""
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, Path as PathParam, Response
from fastapi.responses import JSONResponse

from database import Conflict, InvalidReference, NotFound, Repository, connect, initialize
from models import Assignment, AssignmentInput, Course, CourseInput, Module, ModuleInput

ID = Annotated[int, PathParam(gt=0)]
DEFAULT_DB = Path(__file__).with_name("study_planner.db")


def create_app(db_path: str | Path | None = None) -> FastAPI:
    db_path = db_path if db_path is not None else os.getenv("DATABASE_PATH", str(DEFAULT_DB))

    @asynccontextmanager
    async def lifespan(app):
        initialize(db_path)
        yield

    app = FastAPI(title="Study Planner API", version="1.0.0", lifespan=lifespan,
                  description="Manage courses, modules and assignments.")

    def get_repo():
        conn = connect(db_path)
        try:
            yield Repository(conn)
        finally:
            conn.close()

    Repo = Annotated[Repository, Depends(get_repo)]
    not_found = {404: {"description": "Record not found"}}
    invalid = {422: {"description": "Validation error or invalid parent ID"}}
    conflict = {409: {"description": "Duplicate module position or related records exist"}}

    @app.exception_handler(NotFound)
    async def handle_not_found(request, exc):
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @app.exception_handler(InvalidReference)
    async def handle_invalid_reference(request, exc):
        return JSONResponse(status_code=422, content={"detail": str(exc)})

    @app.exception_handler(Conflict)
    async def handle_conflict(request, exc):
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    @app.get("/api/courses", response_model=list[Course], tags=["Courses"])
    def list_courses(repo: Repo):
        return repo.list_records("courses")

    @app.post("/api/courses", response_model=Course, status_code=201, tags=["Courses"])
    def create_course(body: CourseInput, repo: Repo):
        return repo.create("courses", body.model_dump(mode="json"))

    @app.get("/api/courses/{course_id}", response_model=Course, responses=not_found, tags=["Courses"])
    def get_course(course_id: ID, repo: Repo):
        return repo.get("courses", course_id)

    @app.put("/api/courses/{course_id}", response_model=Course, responses=not_found, tags=["Courses"])
    def update_course(course_id: ID, body: CourseInput, repo: Repo):
        return repo.update("courses", course_id, body.model_dump(mode="json"))

    @app.delete("/api/courses/{course_id}", status_code=204, responses={**not_found, **conflict}, tags=["Courses"])
    def delete_course(course_id: ID, repo: Repo):
        repo.delete("courses", course_id)
        return Response(status_code=204)

    @app.get("/api/courses/{course_id}/modules", response_model=list[Module], responses=not_found, tags=["Courses"])
    def course_modules(course_id: ID, repo: Repo):
        return repo.list_records("modules", course_id)

    @app.get("/api/courses/{course_id}/assignments", response_model=list[Assignment], responses=not_found, tags=["Courses"])
    def course_assignments(course_id: ID, repo: Repo):
        return repo.course_assignments(course_id)

    @app.get("/api/modules", response_model=list[Module], tags=["Modules"])
    def list_modules(repo: Repo):
        return repo.list_records("modules")

    @app.post("/api/modules", response_model=Module, status_code=201, responses={**invalid, **conflict}, tags=["Modules"])
    def create_module(body: ModuleInput, repo: Repo):
        return repo.create("modules", body.model_dump(mode="json"))

    @app.get("/api/modules/{module_id}", response_model=Module, responses=not_found, tags=["Modules"])
    def get_module(module_id: ID, repo: Repo):
        return repo.get("modules", module_id)

    @app.put("/api/modules/{module_id}", response_model=Module, responses={**not_found, **invalid, **conflict}, tags=["Modules"])
    def update_module(module_id: ID, body: ModuleInput, repo: Repo):
        return repo.update("modules", module_id, body.model_dump(mode="json"))

    @app.delete("/api/modules/{module_id}", status_code=204, responses={**not_found, **conflict}, tags=["Modules"])
    def delete_module(module_id: ID, repo: Repo):
        repo.delete("modules", module_id)
        return Response(status_code=204)

    @app.get("/api/modules/{module_id}/course", response_model=Course, responses=not_found, tags=["Modules"])
    def module_course(module_id: ID, repo: Repo):
        module = repo.get("modules", module_id)
        return repo.get("courses", module["course_id"])

    @app.get("/api/modules/{module_id}/assignments", response_model=list[Assignment], responses=not_found, tags=["Modules"])
    def module_assignments(module_id: ID, repo: Repo):
        return repo.list_records("assignments", module_id)

    @app.get("/api/assignments", response_model=list[Assignment], tags=["Assignments"])
    def list_assignments(repo: Repo):
        return repo.list_records("assignments")

    @app.post("/api/assignments", response_model=Assignment, status_code=201, responses=invalid, tags=["Assignments"])
    def create_assignment(body: AssignmentInput, repo: Repo):
        return repo.create("assignments", body.model_dump(mode="json"))

    @app.get("/api/assignments/{assignment_id}", response_model=Assignment, responses=not_found, tags=["Assignments"])
    def get_assignment(assignment_id: ID, repo: Repo):
        return repo.get("assignments", assignment_id)

    @app.put("/api/assignments/{assignment_id}", response_model=Assignment, responses={**not_found, **invalid}, tags=["Assignments"])
    def update_assignment(assignment_id: ID, body: AssignmentInput, repo: Repo):
        return repo.update("assignments", assignment_id, body.model_dump(mode="json"))

    @app.delete("/api/assignments/{assignment_id}", status_code=204, responses=not_found, tags=["Assignments"])
    def delete_assignment(assignment_id: ID, repo: Repo):
        repo.delete("assignments", assignment_id)
        return Response(status_code=204)

    return app


app = create_app()
