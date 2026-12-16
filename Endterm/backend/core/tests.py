import secrets
from django.core.management import call_command
from rest_framework.test import APITestCase

class AstraLiteTests(APITestCase):
    def setUp(self):
        call_command("seed_signs", verbosity=0)
        self.password = secrets.token_urlsafe(24)
        self.signup = {"username": "tester_"+secrets.token_hex(6), "password": self.password}
        self.sign = self.client.get("/api/signs/?page_size=100").data["results"][0]["id"]

    def register(self):
        response = self.client.post("/api/auth/signup/", self.signup, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.client.credentials(HTTP_AUTHORIZATION="Token "+response.data["token"])
        return response.data["token"]

    def mood(self):
        response = self.client.post("/api/moods/", {"mood":"calm","intensity":3,"zodiac":self.sign,"date":"2026-12-16","note":"Quiet evening"},format="json")
        self.assertEqual(response.status_code,201,response.data)
        return response.data["id"]

    def test_public_library_and_private_routes(self):
        r = self.client.get("/api/signs/?element=Fire&search=Aries&ordering=name&page_size=4")
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.data["count"],1)
        self.assertEqual(self.client.get("/api/signs/"+str(self.sign)+"/").status_code,200)
        self.assertEqual(self.client.get("/api/moods/").status_code,401)
        self.assertEqual(self.client.get("/api/journal/").status_code,401)
        self.assertEqual(self.client.get("/api/profile/").status_code,401)
        self.assertEqual(self.client.post("/api/signs/",{}).status_code,405)

    def test_auth_profile_and_logout(self):
        token = self.register()
        self.assertEqual(self.client.get("/api/profile/").data["username"],self.signup["username"])
        self.assertEqual(self.client.patch("/api/profile/",{"display_name":"Sky","zodiac":self.sign},format="json").status_code,200)
        self.assertEqual(self.client.get("/api/profile/").data["display_name"],"Sky")
        self.assertEqual(self.client.post("/api/auth/logout/").status_code,204)
        self.assertEqual(self.client.get("/api/profile/").status_code,401)
        self.client.credentials()
        self.assertEqual(self.client.post("/api/auth/login/",{**self.signup,"password":"not valid"},format="json").status_code,400)
        r=self.client.post("/api/auth/login/",self.signup,format="json")
        self.assertEqual(r.status_code,200)
        self.assertNotEqual(r.data["token"],token)

    def test_mood_crud_filter_pagination_summary(self):
        self.register()
        first=self.mood()
        self.mood()
        response=self.client.get("/api/moods/?search=Quiet&mood=calm&ordering=-intensity&page_size=1")
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.data["count"],2)
        self.assertEqual(len(response.data["results"]),1)
        self.assertIsNotNone(response.data["next"])
        self.assertEqual(self.client.get(f"/api/moods/{first}/").status_code,200)
        self.assertEqual(self.client.patch(f"/api/moods/{first}/",{"intensity":6},format="json").status_code,400)
        self.assertEqual(self.client.patch(f"/api/moods/{first}/",{"intensity":5},format="json").status_code,200)
        self.assertEqual(self.client.get("/api/moods/summary/").data["average_intensity"],4.0)
        self.assertEqual(self.client.put(f"/api/moods/{first}/",{"mood":"happy","intensity":4,"zodiac":self.sign,"date":"2026-12-15","note":"New"},format="json").status_code,200)
        self.assertEqual(self.client.delete(f"/api/moods/{first}/").status_code,204)
        self.assertEqual(self.client.get(f"/api/moods/{first}/").status_code,404)

    def test_journal_and_owner_isolation(self):
        self.register()
        mood=self.mood()
        journal_data={"title":"Evening","body":"Reflection","date":"2026-12-16","mood_entry":mood}
        r=self.client.post("/api/journal/",journal_data,format="json")
        self.assertEqual(r.status_code,201,r.data)
        journal=r.data["id"]
        self.assertEqual(self.client.get("/api/journal/?search=Reflection").data["count"],1)
        self.assertEqual(self.client.get(f"/api/journal/{journal}/").status_code,200)
        self.assertEqual(self.client.patch(f"/api/journal/{journal}/",{"title":"New evening"},format="json").status_code,200)
        self.assertEqual(self.client.put(f"/api/journal/{journal}/",journal_data,format="json").status_code,200)
        old = self.client._credentials.copy()
        self.client.credentials()
        self.signup["username"] += "_other"
        self.register()
        self.assertEqual(self.client.get("/api/moods/").data["count"],0)
        self.assertEqual(self.client.get("/api/journal/").data["count"],0)
        for path in [f"/api/moods/{mood}/", f"/api/journal/{journal}/"]:
            self.assertEqual(self.client.get(path).status_code,404)
            self.assertEqual(self.client.patch(path,{},format="json").status_code,404)
            self.assertEqual(self.client.delete(path).status_code,404)
        self.assertEqual(self.client.post("/api/journal/",journal_data,format="json").status_code,400)
        self.client.credentials(**old)
        self.assertEqual(self.client.delete(f"/api/moods/{mood}/").status_code,204)
        self.assertIsNone(self.client.get(f"/api/journal/{journal}/").data["mood_entry"])
        self.assertEqual(self.client.delete(f"/api/journal/{journal}/").status_code,204)

    def test_validation(self):
        self.register()
        self.assertEqual(self.client.post("/api/moods/",{"mood":"invalid","intensity":0},format="json").status_code,400)
        self.assertEqual(self.client.post("/api/journal/",{"title":"","body":"","date":"abc"},format="json").status_code,400)
        self.client.credentials()
        self.assertEqual(self.client.post("/api/auth/signup/",self.signup,format="json").status_code,400)
        self.assertEqual(self.client.post("/api/auth/signup/",{"username":"weak","password":"12345678"},format="json").status_code,400)
