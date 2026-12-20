from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APITestCase
User=get_user_model()
class NetworkTests(APITestCase):
    def setUp(self):
        self.a=User.objects.create_user(username="a",email="a@test.com",name="A",password="Pass12345!",role="user")
        self.b=User.objects.create_user(username="b",email="b@test.com",name="B",password="Pass12345!",role="technician")
        self.client.force_authenticate(self.a)
    def test_profile_people_connect_endorse_recommend(self):
        self.assertEqual(self.client.put("/api/network/me/profile/",{"headline":"IT Student","skills":"Python, Django","location":"Bahawalpur"},format="json").status_code,200)
        self.assertEqual(len(self.client.get("/api/network/people/").data),1)
        cid=self.client.post(f"/api/network/connect/{self.b.id}/").data["id"]
        self.client.force_authenticate(self.b)
        self.assertEqual(self.client.post(f"/api/network/connections/{cid}/accept/").data["status"],"accepted")
        self.assertEqual(self.client.post(f"/api/network/endorse/{self.a.id}/",{"skill":"Python"},format="json").status_code,201)
        self.assertEqual(self.client.post(f"/api/network/recommend/{self.a.id}/",{"text":"Great work"},format="json").status_code,201)
        d=self.client.get(f"/api/network/people/{self.a.id}/").data
        self.assertEqual(d["headline"],"IT Student"); self.assertEqual(d["endorsements"],1)
    def test_jobs_apply(self):
        self.client.force_authenticate(self.b)
        job=self.client.post("/api/network/jobs/",{"title":"IT Intern","company":"Next Step","description":"Help desk","skills":"Python"},format="json")
        self.assertEqual(job.status_code,201)
        self.client.force_authenticate(self.a)
        self.assertEqual(self.client.post(f"/api/network/jobs/{job.data['id']}/apply/",{"cover_note":"Hi"},format="json").status_code,201)
        self.assertEqual(len(self.client.get("/api/network/jobs/my-applications/").data),1)
        self.client.force_authenticate(self.b)
        self.assertEqual(len(self.client.get(f"/api/network/jobs/{job.data['id']}/applicants/").data),1)
    def test_feed_like_comment_delete(self):
        p=self.client.post("/api/network/feed/",{"text":"Hello IT"},format="json"); self.assertEqual(p.status_code,201)
        pid=p.data["id"]
        self.assertTrue(self.client.post(f"/api/network/feed/{pid}/like/").data["liked"])
        self.assertEqual(self.client.post(f"/api/network/feed/{pid}/comment/",{"text":"Nice"},format="json").status_code,201)
        self.assertEqual(self.client.delete(f"/api/network/feed/{pid}/").status_code,204)
    def test_direct_chat_both_participants(self):
        r=self.client.post("/api/chat/rooms/direct/",{"user_id":self.b.id},format="json")
        self.assertEqual(r.status_code,200); room=r.data["id"]
        self.assertEqual(self.client.post(f"/api/chat/rooms/{room}/send/",{"message":"Hi"},format="json").status_code,201)
        self.client.force_authenticate(self.b)
        # same room returned, peer can read + reply, no system ack in DM
        r2=self.client.post("/api/chat/rooms/direct/",{"user_id":self.a.id},format="json")
        self.assertEqual(r2.data["id"],room)
        msgs=[m["message"] for m in r2.data["messages"]]
        self.assertIn("Hi",msgs); self.assertEqual(len(msgs),1)
        self.assertEqual(self.client.post(f"/api/chat/rooms/{room}/send/",{"message":"Hello"},format="json").status_code,201)
        c=User.objects.create_user(username="c",email="c@test.com",name="C",password="Pass12345!",role="user")
        self.client.force_authenticate(c)
        self.assertEqual(self.client.get(f"/api/chat/rooms/{room}/").status_code,404)

    def test_feed_photo_video_youtube(self):
        png=SimpleUploadedFile("p.png",b"\x89PNG\r\n\x1a\n",content_type="image/png")
        r=self.client.post("/api/network/feed/",{"text":"photo","media":png},format="multipart")
        self.assertEqual(r.status_code,201); self.assertEqual(r.data["media_type"],"image")
        self.assertTrue(r.data["media_url"].startswith("data:image/png;base64,"))
        mp4=SimpleUploadedFile("v.mp4",b"\x00\x00\x00\x18ftypmp42",content_type="video/mp4")
        r=self.client.post("/api/network/feed/",{"media":mp4},format="multipart")
        self.assertEqual(r.status_code,201); self.assertEqual(r.data["media_type"],"video")
        r=self.client.post("/api/network/feed/",{"text":"yt","media_url":"https://youtu.be/dQw4w9WgXcQ"},format="json")
        self.assertEqual(r.status_code,201); self.assertEqual(r.data["media_type"],"youtube")
        self.assertIn("youtube.com/embed/",r.data["media_url"])
        bad=SimpleUploadedFile("x.exe",b"MZ",content_type="application/octet-stream")
        self.assertEqual(self.client.post("/api/network/feed/",{"text":"bad","media":bad},format="multipart").status_code,400)
        big=SimpleUploadedFile("big.png",b"0"*(5*1024*1024+1),content_type="image/png")
        self.assertEqual(self.client.post("/api/network/feed/",{"text":"big","media":big},format="multipart").status_code,400)
        self.assertEqual(self.client.post("/api/network/feed/",{"media_url":"https://example.com/v"},format="json").status_code,400)
    def test_feed_save_share_location(self):
        p=self.client.post("/api/network/feed/",{"text":"Save me #it","location":"Bahawalpur"},format="json")
        self.assertEqual(p.status_code,201); self.assertEqual(p.data["location"],"Bahawalpur")
        pid=p.data["id"]
        r=self.client.post(f"/api/network/feed/{pid}/save/"); self.assertTrue(r.data["saved"]); self.assertEqual(r.data["saves_count"],1)
        self.assertEqual(len(self.client.get("/api/network/feed/?saved=true").data),1)
        r=self.client.post(f"/api/network/feed/{pid}/share/"); self.assertEqual(r.data["shares_count"],1)
        r=self.client.post(f"/api/network/feed/{pid}/save/"); self.assertFalse(r.data["saved"])
        self.assertEqual(len(self.client.get("/api/network/feed/?saved=true").data),0)
