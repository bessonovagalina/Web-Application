"""Run against a dedicated, freshly seeded PostgreSQL test database."""
import os
import unittest
import uuid

import jwt
from fastapi.testclient import TestClient

from database import connect
from main import app
from security import SECRET, ISSUER


class StudyPlannerTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)
        self.accounts = []
        self.addCleanup(self.cleanup_accounts)

    def cleanup_accounts(self):
        with connect() as db:
            for uid in self.accounts:
                db.execute("DELETE FROM users WHERE id=%s", (uid,))

    def signup(self):
        username = "test_" + uuid.uuid4().hex[:16]
        result = self.client.post("/api/auth/signup", json={"username": username, "password": "StrongPass123!"})
        self.assertEqual(result.status_code, 201, result.text)
        data = result.json()
        self.accounts.append(data["user"]["id"])
        return username, {"Authorization": "Bearer " + data["access_token"]}

    def create(self, resource, headers, data):
        result = self.client.post("/api/" + resource, headers=headers, json=data)
        self.assertEqual(result.status_code, 201, result.text)
        return result.json()

    def test_seed_and_public_catalog(self):
        with connect() as db:
            for table in ("users", "profiles", "courses", "tasks", "tags", "task_tags"):
                self.assertGreaterEqual(db.execute("SELECT COUNT(*) AS n FROM " + table).fetchone()["n"], 10)
        self.assertGreaterEqual(len(self.client.get("/api/catalog").json()), 10)
        self.assertEqual(self.client.get("/api/health").json(), {"status": "healthy"})

    def test_auth_and_password_rotation(self):
        username, h = self.signup()
        for method, path, kwargs in (
            ("GET", "/api/users/me", {}), ("POST", "/api/courses", {"json":{"title":"X"}}),
            ("PUT", "/api/courses/1", {"json":{"title":"X"}}),
            ("PATCH", "/api/courses/1", {"json":{"title":"X"}}), ("DELETE", "/api/courses/1", {})
        ):
            self.assertEqual(self.client.request(method, path, **kwargs).status_code, 401)
        self.assertEqual(self.client.post("/api/auth/login", json={"username":username,"password":"wrongpass"}).status_code, 401)
        self.assertEqual(self.client.get("/api/users/me",headers=h).json()["username"], username)
        self.assertEqual(self.client.get("/api/profile",headers=h).json()["display_name"], username)
        update = self.client.patch("/api/users/me", headers=h, json={"username":username+"_a"})
        self.assertEqual(update.status_code, 200)
        changed = self.client.post("/api/users/me/password",headers=h,json={"current_password":"StrongPass123!","new_password":"Different123!"})
        self.assertEqual(changed.status_code, 200, changed.text)
        self.assertEqual(self.client.get("/api/users/me", headers=h).status_code, 401)
        new_h = {"Authorization":"Bearer "+changed.json()["access_token"]}
        self.assertEqual(self.client.get("/api/users/me", headers=new_h).status_code, 200)
        invalid = jwt.encode({"sub":"1","ver":0,"iss":ISSUER,"iat":0,"exp":1}, SECRET, algorithm="HS256")
        self.assertEqual(self.client.get("/api/users/me",headers={"Authorization":"Bearer "+invalid}).status_code,401)
        self.assertEqual(self.client.get("/api/users/me",headers={"Authorization":"Bearer corrupted"}).status_code,401)

    def test_crud_relationships_and_isolation(self):
        _, a = self.signup()
        _, b = self.signup()
        course = self.create("courses", a, {"title":"Test course", "is_public":False})
        tag1 = self.create("tags", a, {"name":"API"})
        tag2 = self.create("tags", a, {"name":"Study"})
        foreign_tag = self.create("tags", b, {"name":"Foreign"})
        data = {"course_id":course["id"],"title":"Task A","due_date":"2026-12-22","tag_ids":[tag1["id"],tag2["id"]]}
        task = self.create("tasks", a, data)
        task2 = self.create("tasks", a, {**data,"title":"Task B","tag_ids":[tag1["id"]]})
        self.assertEqual(len(self.client.get(f"/api/courses/{course['id']}/tasks", headers=a).json()),2)
        self.assertEqual(len(self.client.get(f"/api/tasks/{task['id']}/tags", headers=a).json()),2)
        self.assertEqual(self.client.get("/api/tasks",headers=b).json(),[])
        self.assertEqual(self.client.get(f"/api/tasks/{task['id']}",headers=b).status_code,404)
        self.assertEqual(self.client.delete(f"/api/courses/{course['id']}",headers=b).status_code,404)
        self.assertEqual(self.client.post("/api/tasks",headers=b,json=data).status_code,422)
        self.assertEqual(self.client.post("/api/tasks",headers=a,json={**data,"tag_ids":[foreign_tag["id"]]}).status_code,422)
        self.assertEqual(self.client.patch(f"/api/tasks/{task['id']}",headers=a,json={"completed":True}).json()["completed"],True)
        self.assertEqual(self.client.patch(f"/api/tasks/{task['id']}",headers=a,json={"title":None}).status_code,422)
        self.assertEqual(self.client.put(f"/api/tasks/{task['id']}",headers=a,json={**data,"tag_ids":[tag2["id"]]}).json()["tag_ids"],[tag2["id"]])
        self.assertEqual(self.client.delete(f"/api/tags/{tag2['id']}",headers=a).status_code,204)
        self.assertEqual(self.client.get(f"/api/tasks/{task['id']}",headers=a).json()["tag_ids"],[])
        self.assertEqual(self.client.delete(f"/api/courses/{course['id']}",headers=a).status_code,204)
        self.assertEqual(self.client.get(f"/api/tasks/{task2['id']}",headers=a).status_code,404)


if __name__ == "__main__":
    unittest.main()
