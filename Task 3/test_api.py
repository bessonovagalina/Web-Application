"""Integration checks against a temporary database; no server setup needed."""
import json
import re
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from main import create_app

HERE = Path(__file__).parent


class StudyPlannerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = Path(self.temp.name) / "test.db"

    def test_collection_requests_and_openapi_coverage(self):
        collection = json.loads((HERE / "Study Planner.postman_collection.json").read_text())
        variables = {v["key"]: v["value"] for v in collection["variable"]}
        normalize = lambda path: re.sub(r"\{[^/]+\}", "{id}", path)
        covered = set()

        def substitute(value):
            return re.sub(r"\{\{(\w+)\}\}", lambda m: str(variables[m[1]]), value)

        with TestClient(create_app(self.db)) as client:
            # Two full runs prove that the collection does not depend on fixed IDs.
            for _ in range(2):
                for item in collection["item"]:
                    with self.subTest(request=item["name"]):
                        request = item["request"]
                        template = request["url"]["raw"].replace("{{baseUrl}}", "")
                        url = substitute(template)
                        script = "\n".join(item["event"][0]["script"]["exec"])
                        expected = int(re.search(r"HTTP (\d+)", script)[1])
                        body = request.get("body")
                        kwargs = {"json": json.loads(substitute(body["raw"]))} if body else {}
                        result = client.request(request["method"], url, **kwargs)
                        self.assertEqual(result.status_code, expected, result.text)
                        if expected < 400:
                            covered.add((request["method"].lower(), normalize(template.replace("{{", "{").replace("}}", "}"))))
                        save = re.search(r'collectionVariables.set\("(\w+)"', script)
                        if save:
                            variables[save[1]] = result.json()["id"]
                        if expected == 204:
                            self.assertEqual(result.content, b"")
                        if expected >= 400:
                            self.assertIn("detail", result.json())
                        if item["name"] == "Get modules of course":
                            self.assertEqual([r["id"] for r in result.json()], [variables["moduleId"]])
                        if item["name"] in ("Get assignments of module", "Get assignments of course"):
                            self.assertEqual([r["id"] for r in result.json()], [variables["assignmentId"]])
                        if item["name"] == "Get parent course of module":
                            self.assertEqual(result.json()["id"], variables["courseId"])
                        if item["name"] == "Update assignment":
                            self.assertIs(result.json()["completed"], True)
                        if item["name"] == "Update course":
                            self.assertEqual(result.json()["title"], "Web Development")
                for resource in ("courses", "modules", "assignments"):
                    self.assertEqual(client.get(f"/api/{resource}").json(), [])
            schema = client.get("/openapi.json").json()
            documented = {(method, normalize(path)) for path, operations in schema["paths"].items()
                          for method in operations}
            self.assertEqual(len(documented), 19)
            self.assertEqual(len(schema["paths"]), 10)
            self.assertEqual(covered, documented)

    def test_persistence_and_validation(self):
        with TestClient(create_app(self.db)) as client:
            course = client.post("/api/courses", json={"title": "  Networks  "}).json()
            self.assertEqual(course["title"], "Networks")
            self.assertEqual(client.get(f"/api/courses/{course['id']}/modules").json(), [])
            for invalid in ({}, {"title": ""}, {"title": "x"*121}, {"title": "Valid", "id": 78}):
                self.assertEqual(client.post("/api/courses", json=invalid).status_code, 422)
            for position in (0, -1, "1"):
                self.assertEqual(client.post("/api/modules", json={
                    "title": "Module", "course_id": course["id"], "position": position}).status_code, 422)
            self.assertEqual(client.get("/api/courses/0").status_code, 422)
            self.assertEqual(client.post("/api/modules", json={
                "title": "Orphan", "course_id": 999999, "position": 1}).status_code, 422)
        with TestClient(create_app(self.db)) as client:
            self.assertEqual(client.get(f"/api/courses/{course['id']}").json(), course)

    def test_related_lists_are_filtered(self):
        with TestClient(create_app(self.db)) as client:
            a = client.post("/api/courses", json={"title": "A"}).json()["id"]
            b = client.post("/api/courses", json={"title": "B"}).json()["id"]
            one = client.post("/api/modules", json={"title": "One","course_id":a,"position":1}).json()["id"]
            two = client.post("/api/modules", json={"title": "Two","course_id":b,"position":1}).json()["id"]
            first = client.post("/api/assignments", json={"title":"A1","module_id":one,"due_date":"2026-12-18"}).json()["id"]
            client.post("/api/assignments", json={"title":"B1","module_id":two,"due_date":"2026-12-18"})
            self.assertEqual([r["id"] for r in client.get(f"/api/courses/{a}/modules").json()], [one])
            self.assertEqual([r["id"] for r in client.get(f"/api/modules/{one}/assignments").json()], [first])
            self.assertEqual([r["id"] for r in client.get(f"/api/courses/{a}/assignments").json()], [first])
            self.assertEqual(client.get(f"/api/modules/{one}/course").json()["id"], a)


if __name__ == "__main__":
    unittest.main()
