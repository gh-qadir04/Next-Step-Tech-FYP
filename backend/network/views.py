from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db.models import Count, Exists, OuterRef, Q
from django.shortcuts import get_object_or_404
from django.db.models import F
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from .models import *
from .serializers import person, ProfileSerializer, JobSerializer, PostSerializer
from notifications.utils import notify
User=get_user_model()

def _bump_preview():
    """v55: invalidate cached home preview after content changes."""
    try: cache.incr("home-preview:ver")
    except ValueError: cache.set("home-preview:ver",1,None)

def conn_status(me,other):
    c=Connection.objects.filter(Q(from_user=me,to_user=other)|Q(from_user=other,to_user=me)).first()
    if not c: return {"status":"none","connection_id":None}
    if c.status=="accepted": return {"status":"connected","connection_id":c.id}
    return {"status":"pending_sent" if c.from_user==me else "pending_received","connection_id":c.id}

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def people(request):
    User.objects.filter(id=request.user.id).update(last_seen=timezone.now())
    q=request.query_params.get("q","")
    users=(User.objects.exclude(id=request.user.id).select_related("professional")
        .annotate(endorsements_count=Count("endorsements_received",distinct=True),
                  recommendations_count=Count("recommendations_received",distinct=True),
                  followers_count_ann=Count("followers_set",distinct=True)))
    if q: users=users.filter(Q(name__icontains=q)|Q(professional__headline__icontains=q)|Q(professional__skills__icontains=q))
    # One query for all my connections instead of one per person (N+1).
    conn_map={}
    for c in Connection.objects.filter(Q(from_user=request.user)|Q(to_user=request.user)):
        other_id=c.to_user_id if c.from_user_id==request.user.id else c.from_user_id
        conn_map[other_id]={"status":"connected" if c.status=="accepted" else ("pending_sent" if c.from_user_id==request.user.id else "pending_received"),"connection_id":c.id}
    following_ids=set(Follow.objects.filter(follower=request.user).values_list("following_id",flat=True))
    out=[]
    for u in users[:100]:
        d=person(u); d.update(conn_map.get(u.id,{"status":"none","connection_id":None}))
        d["following"]=u.id in following_ids; d["followers_count"]=u.followers_count_ann; out.append(d)
    return Response(out)

@api_view(["GET","PUT"])
@permission_classes([IsAuthenticated])
def my_profile(request):
    p,_=ProfessionalProfile.objects.get_or_create(user=request.user)
    if request.method=="PUT":
        s=ProfileSerializer(p,data=request.data,partial=True); s.is_valid(raise_exception=True); s.save()
    accepted=Connection.objects.filter(status="accepted").filter(Q(from_user=request.user)|Q(to_user=request.user)).count()
    return Response({**person(request.user),**ProfileSerializer(p).data,
        "email":request.user.email,"phone":request.user.phone,
        "posts_count":request.user.community_posts.count(),
        "connections_count":accepted,"following_count":accepted+request.user.following_set.count(),"followers_count":request.user.followers_set.count(),"profile_views_count":request.user.profile_views_received.count()})

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def person_detail(request,user_id):
    u=get_object_or_404(User,id=user_id)
    if u.id!=request.user.id: ProfileView.objects.update_or_create(viewer=request.user,subject=u)
    d=person(u); d.update(conn_status(request.user,u))
    d["following"]=Follow.objects.filter(follower=request.user,following=u).exists()
    d["followers_count"]=u.followers_set.count(); d["following_count"]=u.following_set.count()
    d["recommendation_list"]=[{"id":r.id,"author_name":r.author.name,"text":r.text,"created_at":r.created_at} for r in u.recommendations_received.all()]
    d["endorsement_list"]=[{"skill":e.skill,"endorser_name":e.endorser.name} for e in u.endorsements_received.all()]
    return Response(d)

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def connections(request):
    mine=(Connection.objects.filter(Q(from_user=request.user)|Q(to_user=request.user))
        .select_related("from_user__professional","to_user__professional")
        .annotate())
    out=[]
    for c in mine:
        other=c.to_user if c.from_user==request.user else c.from_user
        out.append({"id":c.id,"status":c.status,"direction":"sent" if c.from_user==request.user else "received","person":person(other)})
    return Response(out)

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def connect(request,user_id):
    other=get_object_or_404(User,id=user_id)
    if other==request.user: return Response({"detail":"Cannot connect to yourself."},400)
    if Connection.objects.filter(Q(from_user=request.user,to_user=other)|Q(from_user=other,to_user=request.user)).exists():
        return Response({"detail":"Connection already exists."},400)
    c=Connection.objects.create(from_user=request.user,to_user=other)
    notify(other,f"{request.user.name} sent you a connection request.","network",email=False,link="/network")
    return Response({"id":c.id,"status":c.status},201)

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def connection_action(request,conn_id,action):
    c=get_object_or_404(Connection,id=conn_id)
    if action=="accept":
        if c.to_user!=request.user: return Response({"detail":"Only receiver can accept."},403)
        c.status="accepted"; c.save()
        notify(c.from_user,f"{request.user.name} accepted your connection request.","network",email=False,link="/network")
        return Response({"status":"accepted"})
    if action in ("reject","remove"):
        if request.user not in (c.from_user,c.to_user): return Response({"detail":"Not your connection."},403)
        c.delete(); return Response({"status":"removed"})
    return Response({"detail":"Unknown action."},400)

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def endorse(request,user_id):
    other=get_object_or_404(User,id=user_id); skill=(request.data.get("skill") or "").strip()
    if other==request.user or not skill: return Response({"detail":"Skill required, cannot endorse yourself."},400)
    e,created=Endorsement.objects.get_or_create(endorser=request.user,endorsed=other,skill=skill)
    if created: notify(other,f"{request.user.name} endorsed your skill: {skill}.","network",email=False,link="/network")
    return Response({"skill":skill,"created":created},201 if created else 200)

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def recommend(request,user_id):
    other=get_object_or_404(User,id=user_id); text=(request.data.get("text") or "").strip()
    if other==request.user or not text: return Response({"detail":"Text required, cannot recommend yourself."},400)
    r=Recommendation.objects.create(author=request.user,subject=other,text=text)
    notify(other,f"{request.user.name} wrote you a recommendation.","network",email=False,link="/network")
    return Response({"id":r.id},201)

@api_view(["GET","POST"])
@permission_classes([IsAuthenticated])
def jobs(request):
    if request.method=="POST":
        if request.user.role not in ("admin","technician"): return Response({"detail":"Only admin/technician can post jobs."},403)
        s=JobSerializer(data=request.data); s.is_valid(raise_exception=True); s.save(posted_by=request.user); _bump_preview()
        return Response(s.data,201)
    q=request.query_params.get("q","")
    qs=(Job.objects.filter(is_open=True).select_related("posted_by")
        .annotate(applications_count_ann=Count("applications",distinct=True)).order_by("-created_at"))
    if q: qs=qs.filter(Q(title__icontains=q)|Q(company__icontains=q)|Q(skills__icontains=q)|Q(location__icontains=q))
    qs=qs[:100]
    data=JobSerializer(qs,many=True).data
    applied=set(JobApplication.objects.filter(applicant=request.user).values_list("job_id",flat=True))
    saved=set(JobSave.objects.filter(user=request.user).values_list("job_id",flat=True))
    for d in data: d["applied"]=d["id"] in applied; d["saved"]=d["id"] in saved
    if request.query_params.get("saved")=="true": data=[d for d in data if d["saved"]]
    return Response(data)

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def apply_job(request,job_id):
    job=get_object_or_404(Job,id=job_id,is_open=True)
    a,created=JobApplication.objects.get_or_create(job=job,applicant=request.user,defaults={"cover_note":request.data.get("cover_note","")})
    if not created: return Response({"detail":"Already applied."},400)
    if job.posted_by_id!=request.user.id:
        notify(job.posted_by,f"{request.user.name} applied for '{job.title}'.","job",email=False,link="/jobs")
    return Response({"id":a.id,"status":a.status},201)

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def my_applications(request):
    return Response([{"id":a.id,"job_title":a.job.title,"company":a.job.company,"status":a.status,"created_at":a.created_at} for a in request.user.job_applications.select_related("job")])

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def applicants(request,job_id):
    job=get_object_or_404(Job,id=job_id)
    if job.posted_by!=request.user and request.user.role!="admin": return Response({"detail":"Only poster/admin."},403)
    return Response([{"id":a.id,"applicant":person(a.applicant),"cover_note":a.cover_note,"status":a.status,"created_at":a.created_at} for a in job.applications.select_related("applicant")])

import base64, re
IMAGE_TYPES={"image/jpeg":"jpg","image/png":"png","image/gif":"gif","image/webp":"webp"}
VIDEO_TYPES={"video/mp4":"mp4","video/webm":"webm"}
def _post_media(request):
    """Return (media_type, media_data, error_response). Upload stored as data URI in DB (Render disk ephemeral)."""
    f=request.FILES.get("media")
    url=(request.data.get("media_url") or "").strip()
    if f and url: return "","",Response({"detail":"Add either a file or a YouTube link, not both."},400)
    if f:
        ctype=(f.content_type or "").lower()
        if ctype in IMAGE_TYPES:
            if f.size>5*1024*1024: return "","",Response({"detail":"Photo must be 5 MB or smaller."},400)
            kind="image"
        elif ctype in VIDEO_TYPES:
            if f.size>20*1024*1024: return "","",Response({"detail":"Video must be 20 MB or smaller."},400)
            kind="video"
        else:
            return "","",Response({"detail":"Only JPG/PNG/GIF/WebP photos or MP4/WebM videos allowed."},400)
        data=base64.b64encode(f.read()).decode()
        return kind,f"data:{ctype};base64,{data}",None
    if url:
        m=re.search(r"(?:youtube\.com/(?:watch\?v=|shorts/|embed/)|youtu\.be/)([A-Za-z0-9_-]{6,20})",url)
        if not m: return "","",Response({"detail":"Only YouTube video links are supported."},400)
        return "youtube",f"https://www.youtube.com/embed/{m.group(1)}",None
    return "","",None

@api_view(["GET","POST"])
@permission_classes([IsAuthenticated])
def feed(request):
    if request.method=="POST":
        text=(request.data.get("text") or "").strip()
        media_type,media_data,err=_post_media(request)
        if err: return err
        if not text and not media_type: return Response({"detail":"Write something or add a photo/video."},400)
        p=Post.objects.create(author=request.user,text=text,media_type=media_type,media_data=media_data,location=(request.data.get("location") or "").strip()[:150]); _bump_preview()
        return Response(PostSerializer(p,context={"user":request.user}).data,201)
    qs=(Post.objects.select_related("author","author__professional")
        .prefetch_related("comments__author","likes","repost_of__author")
        .annotate(likes_count_ann=Count("likes",distinct=True),
                  saves_count_ann=Count("saves",distinct=True), reposts_count_ann=Count("reposts",distinct=True),
                  liked_flag=Exists(PostLike.objects.filter(post=OuterRef("pk"),user=request.user)),
                  saved_flag=Exists(PostSave.objects.filter(post=OuterRef("pk"),user=request.user)))
        .order_by("-created_at"))
    if request.query_params.get("saved")=="true": qs=qs.filter(saves__user=request.user)
    if request.query_params.get("following")=="true":
        # Following tab: posts from accepted connections only
        peer_ids=set(Connection.objects.filter(status="accepted",from_user=request.user).values_list("to_user_id",flat=True))
        peer_ids|=set(Connection.objects.filter(status="accepted",to_user=request.user).values_list("from_user_id",flat=True))
        peer_ids|=set(Follow.objects.filter(follower=request.user).values_list("following_id",flat=True))
        qs=qs.filter(author_id__in=peer_ids)
    tag=(request.query_params.get("tag") or "").strip().lstrip("#")
    if tag: qs=qs.filter(text__icontains="#"+tag)
    posts=list(qs[:50])
    Post.objects.filter(id__in=[x.id for x in posts]).exclude(author=request.user).update(views_count=F("views_count")+1)
    for x in posts:
        if x.author_id!=request.user.id: x.views_count+=1
    User.objects.filter(id=request.user.id).update(last_seen=timezone.now())
    return Response(PostSerializer(posts,many=True,context={"user":request.user}).data)

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def like_post(request,post_id):
    p=get_object_or_404(Post,id=post_id); like,created=PostLike.objects.get_or_create(post=p,user=request.user)
    if not created: like.delete(); _bump_preview()
    elif p.author_id!=request.user.id:
        notify(p.author,f"{request.user.name} liked your post.","network",email=False,link=f"/community?post={p.id}")
    counts={}
    for r in p.likes.values_list("reaction",flat=True): counts[r]=counts.get(r,0)+1
    mine=p.likes.filter(user=request.user).values_list("reaction",flat=True).first()
    return Response({"liked":created,"likes_count":p.likes.count(),"my_reaction":mine,"reactions":counts})

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def comment_post(request,post_id):
    p=get_object_or_404(Post,id=post_id); text=(request.data.get("text") or "").strip()
    if not text: return Response({"detail":"Text required."},400)
    c=Comment.objects.create(post=p,author=request.user,text=text); _bump_preview()
    if p.author_id!=request.user.id:
        notify(p.author,f"{request.user.name} commented on your post: {text[:80]}","network",email=False,link=f"/community?post={p.id}&comments=1")
    return Response({"id":c.id,"author_name":request.user.name,"text":c.text},201)

@api_view(["GET","DELETE"])
@permission_classes([IsAuthenticated])
def post_detail(request,post_id):
    """Single post (notification deep-link target) or delete own post."""
    if request.method=="GET":
        qs=(Post.objects.select_related("author","author__professional")
            .prefetch_related("comments__author","likes","repost_of__author")
            .annotate(likes_count_ann=Count("likes",distinct=True),
                      saves_count_ann=Count("saves",distinct=True), reposts_count_ann=Count("reposts",distinct=True),
                      liked_flag=Exists(PostLike.objects.filter(post=OuterRef("pk"),user=request.user)),
                      saved_flag=Exists(PostSave.objects.filter(post=OuterRef("pk"),user=request.user))))
        p=get_object_or_404(qs,id=post_id)
        if p.author_id!=request.user.id:
            Post.objects.filter(id=p.id).update(views_count=F("views_count")+1); p.views_count+=1
        return Response(PostSerializer(p,context={"user":request.user}).data)
    p=get_object_or_404(Post,id=post_id)
    if p.author!=request.user and request.user.role!="admin": return Response({"detail":"Only author/admin."},403)
    p.delete(); return Response(status=204)

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def save_post(request,post_id):
    p=get_object_or_404(Post,id=post_id); s,created=PostSave.objects.get_or_create(post=p,user=request.user)
    if not created: s.delete()
    elif p.author_id!=request.user.id:
        notify(p.author,f"{request.user.name} saved your post.","network",email=False,link=f"/community?post={p.id}")
    return Response({"saved":created,"saves_count":p.saves.count()})

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def share_post(request,post_id):
    p=get_object_or_404(Post,id=post_id); p.shares_count+=1; p.save(update_fields=["shares_count"])
    if p.author_id!=request.user.id:
        notify(p.author,f"{request.user.name} shared your post.","network",email=False,link=f"/community?post={p.id}")
    return Response({"shares_count":p.shares_count})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def react_post(request,post_id):
    p=get_object_or_404(Post,id=post_id); reaction=(request.data.get("reaction") or "like").lower()
    if reaction not in dict(PostLike.REACTIONS): return Response({"detail":"Unknown reaction."},400)
    like,created=PostLike.objects.get_or_create(post=p,user=request.user,defaults={"reaction":reaction})
    if not created:
        if like.reaction==reaction: like.delete(); created=False
        else: like.reaction=reaction; like.save(update_fields=["reaction"]); created=True
    elif p.author_id!=request.user.id:
        notify(p.author,f"{request.user.name} reacted ({reaction}) to your post.","network",email=False,link=f"/community?post={p.id}")
    counts={}
    for r in p.likes.values_list("reaction",flat=True): counts[r]=counts.get(r,0)+1
    return Response({"my_reaction":reaction if created else None,"liked":created,"likes_count":p.likes.count(),"reactions":counts})

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def repost_post(request,post_id):
    p=get_object_or_404(Post,id=post_id); root=p.repost_of or p
    if Post.objects.filter(author=request.user,repost_of=root).exists():
        return Response({"detail":"Already reposted.","reposts_count":root.reposts.count()},400)
    r=Post.objects.create(author=request.user,text=(request.data.get("text") or "").strip()[:500],repost_of=root)
    if root.author_id!=request.user.id:
        notify(root.author,f"{request.user.name} reposted your post.","network",email=False,link=f"/community?post={r.id}")
    return Response({"id":r.id,"reposts_count":root.reposts.count()},201)

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def follow_user(request,user_id):
    other=get_object_or_404(User,id=user_id)
    if other==request.user: return Response({"detail":"Cannot follow yourself."},400)
    f,created=Follow.objects.get_or_create(follower=request.user,following=other)
    if not created: f.delete()
    elif other.id!=request.user.id:
        notify(other,f"{request.user.name} started following you.","network",email=False,link="/network")
    return Response({"following":created,"followers_count":other.followers_set.count()})

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def global_search(request):
    q=(request.query_params.get("q") or "").strip()
    if len(q)<2: return Response({"people":[],"jobs":[],"posts":[]})
    people_qs=User.objects.exclude(id=request.user.id).select_related("professional").filter(Q(name__icontains=q)|Q(professional__headline__icontains=q)|Q(professional__skills__icontains=q))[:6]
    jobs_qs=Job.objects.filter(is_open=True).select_related("posted_by").filter(Q(title__icontains=q)|Q(company__icontains=q)|Q(skills__icontains=q))[:6]
    posts_qs=Post.objects.select_related("author").filter(text__icontains=q)[:6]
    return Response({"people":[person(u) for u in people_qs],
      "jobs":[{"id":j.id,"title":j.title,"company":j.company,"location":j.location} for j in jobs_qs],
      "posts":[{"id":x.id,"author_name":x.author.name,"text":x.text[:140]} for x in posts_qs]})

@api_view(["GET"])
@permission_classes([AllowAny])
def home_preview(request):
    """Public front-page preview: latest posts + open jobs (no emails/private data)."""
    key=f"home-preview:v{cache.get('home-preview:ver',0)}"
    hit=cache.get(key)
    if hit is not None:
        resp=Response(hit); resp["Cache-Control"]="public, max-age=120, stale-while-revalidate=600"; return resp
    posts=(Post.objects.select_related("author","author__professional")
        .annotate(likes_count_ann=Count("likes",distinct=True),
                  comments_count_ann=Count("comments",distinct=True))
        .order_by("-created_at")[:6])
    jobs=Job.objects.filter(is_open=True).select_related("posted_by").order_by("-created_at")[:6]
    data={
      "posts":[{"id":x.id,"author_name":x.author.name,"author_role":x.author.role,
        "author_headline":getattr(getattr(x.author,"professional",None),"headline",""),
        "author_avatar":x.author.avatar_data if x.author.avatar_data and len(x.author.avatar_data)<300000 else None,"text":x.text,"media_type":x.media_type,
        "media_url":x.media_data if x.media_type=="youtube" else (x.media_data if len(x.media_data or "")<400000 else ""),
        "location":x.location,"created_at":x.created_at,"likes_count":x.likes_count_ann,
        "comments_count":x.comments_count_ann,"shares_count":x.shares_count} for x in posts],
      "jobs":[{"id":j.id,"title":j.title,"company":j.company,"location":j.location,
        "job_type":j.job_type,"description":j.description,"skills":j.skills,
        "posted_by_name":j.posted_by.name,"created_at":j.created_at} for j in jobs]}
    cache.set(key,data,120)
    resp=Response(data); resp["Cache-Control"]="public, max-age=120, stale-while-revalidate=600"; return resp

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def save_job(request,job_id):
    job=get_object_or_404(Job,id=job_id)
    s,created=JobSave.objects.get_or_create(job=job,user=request.user)
    if not created: s.delete(); return Response({"saved":False})
    return Response({"saved":True},201)
