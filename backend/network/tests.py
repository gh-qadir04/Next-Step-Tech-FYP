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

    def test_feed_following_and_profile_stats(self):
        # b posts, a posts, stranger c posts
        self.client.force_authenticate(self.b)
        self.client.post("/api/network/feed/",{"text":"from connection"},format="json")
        c=User.objects.create_user(username="c2",email="c2@test.com",name="C2",password="x12345678",role="user")
        self.client.force_authenticate(c)
        self.client.post("/api/network/feed/",{"text":"from stranger"},format="json")
        self.client.force_authenticate(self.a)
        self.client.post("/api/network/feed/",{"text":"my own post"},format="json")
        # before connecting, Following is empty
        self.assertEqual(len(self.client.get("/api/network/feed/?following=true").data),0)
        cid=self.client.post(f"/api/network/connect/{self.b.id}/").data["id"]
        # pending is not following yet
        self.assertEqual(len(self.client.get("/api/network/feed/?following=true").data),0)
        self.client.force_authenticate(self.b)
        self.client.post(f"/api/network/connections/{cid}/accept/")
        self.client.force_authenticate(self.a)
        feed=self.client.get("/api/network/feed/?following=true").data
        self.assertEqual([p["text"] for p in feed],["from connection"])
        self.assertEqual(len(self.client.get("/api/network/feed/").data),3)
        me=self.client.get("/api/network/me/profile/").data
        self.assertEqual(me["posts_count"],1); self.assertEqual(me["connections_count"],1)
        self.assertEqual(me["following_count"],1); self.assertEqual(me["email"],"a@test.com")
    def test_linkedin_notifications(self):
        from notifications.models import Notification
        # b posts; a likes + comments -> b notified (link /community)
        self.client.force_authenticate(self.b)
        pid=self.client.post("/api/network/feed/",{"text":"hello"},format="json").data["id"]
        self.client.force_authenticate(self.a)
        self.client.post(f"/api/network/feed/{pid}/like/")
        self.client.post(f"/api/network/feed/{pid}/comment/",{"text":"nice"},format="json")
        notes=Notification.objects.filter(user=self.b)
        self.assertEqual(notes.count(),2)
        self.assertTrue(all(n.link.startswith(f"/community?post={pid}") and n.type=="network" for n in notes))
        self.assertTrue(Notification.objects.filter(user=self.b,message__icontains="commented",link=f"/community?post={pid}&comments=1").exists())
        # self-like creates no notification
        self.client.force_authenticate(self.b)
        self.client.post(f"/api/network/feed/{pid}/like/")
        self.assertEqual(Notification.objects.filter(user=self.b).count(),2)
        # connection request -> b, accepted -> a
        self.client.force_authenticate(self.a)
        cid=self.client.post(f"/api/network/connect/{self.b.id}/").data["id"]
        self.assertTrue(Notification.objects.filter(user=self.b,message__icontains="connection request",link="/network").exists())
        self.client.force_authenticate(self.b)
        self.client.post(f"/api/network/connections/{cid}/accept/")
        self.assertTrue(Notification.objects.filter(user=self.a,message__icontains="accepted",link="/network").exists())
        # endorsement + recommendation -> a
        self.client.post(f"/api/network/endorse/{self.a.id}/",{"skill":"Python"},format="json")
        self.client.post(f"/api/network/recommend/{self.a.id}/",{"text":"Great"},format="json")
        self.assertTrue(Notification.objects.filter(user=self.a,message__icontains="endorsed").exists())
        self.assertTrue(Notification.objects.filter(user=self.a,message__icontains="recommendation").exists())
        # job application -> poster b
        job=self.client.post("/api/network/jobs/",{"title":"Intern","company":"NST","description":"x"},format="json").data
        self.client.force_authenticate(self.a)
        self.client.post(f"/api/network/jobs/{job['id']}/apply/",{"cover_note":"hi"},format="json")
        self.assertTrue(Notification.objects.filter(user=self.b,type="job",link="/jobs").exists())
        # direct message -> b, link to room; unread via API + mark read
        room=self.client.post("/api/chat/rooms/direct/",{"user_id":self.b.id},format="json").data["id"]
        self.client.post(f"/api/chat/rooms/{room}/send/",{"message":"Salaam"},format="json")
        note=Notification.objects.filter(user=self.b,type="chat").latest("created_at")
        self.assertEqual(note.link,f"/chat?room={room}")
        self.client.force_authenticate(self.b)
        unread=self.client.get("/api/notifications/?unread=true").data
        unread=unread["results"] if isinstance(unread,dict) else unread
        self.assertGreaterEqual(len(unread),1)
        self.assertEqual(self.client.post(f"/api/notifications/{note.id}/mark_read/").status_code,200)
        note.refresh_from_db(); self.assertTrue(note.is_read)
        # save + share notify author with post deep-link; single-post fetch works
        self.client.force_authenticate(self.a)
        self.client.post(f"/api/network/feed/{pid}/save/")
        self.client.post(f"/api/network/feed/{pid}/share/")
        self.assertTrue(Notification.objects.filter(user=self.b,message__icontains="saved your post",link=f"/community?post={pid}").exists())
        self.assertTrue(Notification.objects.filter(user=self.b,message__icontains="shared your post",link=f"/community?post={pid}").exists())
        single=self.client.get(f"/api/network/feed/{pid}/")
        self.assertEqual(single.status_code,200); self.assertEqual(single.data["id"],pid)
        self.assertEqual(self.client.get("/api/network/feed/999999/").status_code,404)

class HomePreviewTests(APITestCase):
    def test_public_home_preview_posts_and_jobs_no_email(self):
        from django.contrib.auth import get_user_model
        from .models import Post, Job
        u=get_user_model().objects.create_user(email="hp@x.com",username="hp",name="HP Tech",password="x",role="technician")
        Post.objects.create(author=u,text="Hello #IT")
        Job.objects.create(posted_by=u,title="IT Support Intern",company="NST",job_type="Internship")
        r=self.client.get("/api/network/home-preview/")  # no auth
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.data["posts"][0]["author_name"],"HP Tech")
        self.assertEqual(r.data["jobs"][0]["job_type"],"Internship")
        self.assertNotIn("hp@x.com",str(r.data))

class LinkedInPackTests(APITestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model
        U=get_user_model()
        self.a=U.objects.create_user(email="pa@x.com",username="pa",name="Pack A",password="x",role="user")
        self.b=U.objects.create_user(email="pb@x.com",username="pb",name="Pack B",password="x",role="technician")
        self.client.force_authenticate(self.b)
        self.pid=self.client.post("/api/network/feed/",{"text":"Great work #Networking"},format="json").data["id"]
        self.client.force_authenticate(self.a)
    def test_reactions_repost_follow_views_search_hashtag(self):
        r=self.client.post(f"/api/network/feed/{self.pid}/react/",{"reaction":"celebrate"},format="json")
        self.assertEqual(r.data["my_reaction"],"celebrate"); self.assertEqual(r.data["reactions"]["celebrate"],1)
        r=self.client.post(f"/api/network/feed/{self.pid}/react/",{"reaction":"insightful"},format="json")
        self.assertEqual(r.data["reactions"],{"insightful":1})  # changed, not double
        r=self.client.post(f"/api/network/feed/{self.pid}/react/",{"reaction":"insightful"},format="json")
        self.assertIsNone(r.data["my_reaction"])  # toggle off
        self.assertEqual(self.client.post(f"/api/network/feed/{self.pid}/react/",{"reaction":"wow"},format="json").status_code,400)
        rp=self.client.post(f"/api/network/feed/{self.pid}/repost/",{},format="json")
        self.assertEqual(rp.status_code,201); self.assertEqual(rp.data["reposts_count"],1)
        self.assertEqual(self.client.post(f"/api/network/feed/{self.pid}/repost/",{},format="json").status_code,400)
        feed=self.client.get("/api/network/feed/").data
        self.assertTrue(any(x["repost_of"]==self.pid for x in feed))
        f=self.client.post(f"/api/network/follow/{self.b.id}/")
        self.assertTrue(f.data["following"])
        following=self.client.get("/api/network/feed/?following=true").data
        self.assertTrue(any(x["id"]==self.pid for x in following))
        tag=self.client.get("/api/network/feed/?tag=Networking").data
        self.assertEqual([x["id"] for x in tag],[self.pid])
        self.client.get(f"/api/network/people/{self.b.id}/")
        self.client.get(f"/api/network/people/{self.b.id}/")
        self.client.force_authenticate(self.b)
        me=self.client.get("/api/network/me/profile/").data
        self.assertEqual(me["profile_views_count"],1); self.assertEqual(me["followers_count"],1)
        s=self.client.get("/api/network/search/?q=Pack").data
        self.assertTrue(s["people"])
        s2=self.client.get("/api/network/search/?q=Networking").data
        self.assertTrue(s2["posts"])

class V53Tests(APITestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model
        U=get_user_model()
        self.a=U.objects.create_user(email="va@x.com",username="va",name="V A",password="x12345678",role="user")
        self.b=U.objects.create_user(email="vb@x.com",username="vb",name="V B",password="x12345678",role="technician")
        self.client.force_authenticate(self.b)
        self.pid=self.client.post("/api/network/feed/",{"text":"hello"},format="json").data["id"]
        self.jid=self.client.post("/api/network/jobs/",{"title":"Intern","company":"NST","description":"d"},format="json").data["id"]
        self.client.force_authenticate(self.a)
    def test_post_views_saved_job_presence(self):
        feed=self.client.get("/api/network/feed/").data
        self.assertEqual([x for x in feed if x["id"]==self.pid][0]["views_count"],1)
        # own post not counted
        self.client.force_authenticate(self.b)
        feed=self.client.get("/api/network/feed/").data
        self.assertEqual([x for x in feed if x["id"]==self.pid][0]["views_count"],1)
        self.client.force_authenticate(self.a)
        self.assertTrue(self.client.post(f"/api/network/jobs/{self.jid}/save/").data["saved"])
        saved=self.client.get("/api/network/jobs/?saved=true").data
        self.assertEqual([j["id"] for j in saved],[self.jid]); self.assertTrue(saved[0]["saved"])
        self.assertFalse(self.client.post(f"/api/network/jobs/{self.jid}/save/").data["saved"])
        people=self.client.get("/api/network/people/").data
        me=[p for p in people if p["id"]==self.b.id][0]
        self.assertIn("is_online",me)
        # b was active recently (feed as b) -> online
        self.assertTrue(me["is_online"])
