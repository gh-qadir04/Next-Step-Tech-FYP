from django.conf import settings
from django.db import models
User=settings.AUTH_USER_MODEL
class ProfessionalProfile(models.Model):
    user=models.OneToOneField(User,on_delete=models.CASCADE,related_name="professional")
    headline=models.CharField(max_length=200,blank=True)
    skills=models.CharField(max_length=500,blank=True,help_text="Comma separated")
    experience=models.TextField(blank=True)
    portfolio_url=models.URLField(blank=True)
    location=models.CharField(max_length=150,blank=True)
    updated_at=models.DateTimeField(auto_now=True)
    @property
    def skill_list(self): return [s.strip() for s in self.skills.split(",") if s.strip()]
class Connection(models.Model):
    PENDING="pending"; ACCEPTED="accepted"
    from_user=models.ForeignKey(User,on_delete=models.CASCADE,related_name="connections_sent")
    to_user=models.ForeignKey(User,on_delete=models.CASCADE,related_name="connections_received")
    status=models.CharField(max_length=20,default=PENDING)
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta:
        unique_together=("from_user","to_user")
        indexes=[models.Index(fields=["status","from_user"]),models.Index(fields=["status","to_user"])]
class Endorsement(models.Model):
    endorser=models.ForeignKey(User,on_delete=models.CASCADE,related_name="endorsements_given")
    endorsed=models.ForeignKey(User,on_delete=models.CASCADE,related_name="endorsements_received")
    skill=models.CharField(max_length=100)
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta: unique_together=("endorser","endorsed","skill")
class Recommendation(models.Model):
    author=models.ForeignKey(User,on_delete=models.CASCADE,related_name="recommendations_given")
    subject=models.ForeignKey(User,on_delete=models.CASCADE,related_name="recommendations_received")
    text=models.TextField()
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta: ordering=["-created_at"]
class Job(models.Model):
    posted_by=models.ForeignKey(User,on_delete=models.CASCADE,related_name="jobs_posted")
    title=models.CharField(max_length=200); company=models.CharField(max_length=150)
    location=models.CharField(max_length=150,blank=True); job_type=models.CharField(max_length=50,default="Full-time")
    description=models.TextField(); skills=models.CharField(max_length=500,blank=True)
    is_open=models.BooleanField(default=True); created_at=models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering=["-created_at"]
        indexes=[models.Index(fields=["is_open","-created_at"])]
class JobApplication(models.Model):
    job=models.ForeignKey(Job,on_delete=models.CASCADE,related_name="applications")
    applicant=models.ForeignKey(User,on_delete=models.CASCADE,related_name="job_applications")
    cover_note=models.TextField(blank=True); status=models.CharField(max_length=30,default="applied")
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta: unique_together=("job","applicant"); ordering=["-created_at"]
class Post(models.Model):
    author=models.ForeignKey(User,on_delete=models.CASCADE,related_name="community_posts")
    text=models.TextField(blank=True); created_at=models.DateTimeField(auto_now_add=True)
    media_type=models.CharField(max_length=20,blank=True)  # image | video | youtube
    media_data=models.TextField(blank=True)  # data URI (upload) or YouTube embed URL
    location=models.CharField(max_length=150,blank=True)
    shares_count=models.PositiveIntegerField(default=0)
    views_count=models.PositiveIntegerField(default=0)
    repost_of=models.ForeignKey('self',null=True,blank=True,on_delete=models.SET_NULL,related_name='reposts')
    class Meta:
        ordering=["-created_at"]
        indexes=[models.Index(fields=["-created_at"]),models.Index(fields=["author","-created_at"])]
class PostLike(models.Model):
    REACTIONS=[("like","Like"),("celebrate","Celebrate"),("support","Support"),("insightful","Insightful")]
    post=models.ForeignKey(Post,on_delete=models.CASCADE,related_name="likes")
    user=models.ForeignKey(User,on_delete=models.CASCADE)
    reaction=models.CharField(max_length=20,choices=REACTIONS,default="like")
    class Meta: unique_together=("post","user")
class Follow(models.Model):
    follower=models.ForeignKey(User,on_delete=models.CASCADE,related_name="following_set")
    following=models.ForeignKey(User,on_delete=models.CASCADE,related_name="followers_set")
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta: unique_together=("follower","following")
class ProfileView(models.Model):
    viewer=models.ForeignKey(User,on_delete=models.CASCADE,related_name="profile_views_made")
    subject=models.ForeignKey(User,on_delete=models.CASCADE,related_name="profile_views_received")
    viewed_at=models.DateTimeField(auto_now=True)
    class Meta: unique_together=("viewer","subject")
class Comment(models.Model):
    post=models.ForeignKey(Post,on_delete=models.CASCADE,related_name="comments")
    author=models.ForeignKey(User,on_delete=models.CASCADE); text=models.TextField()
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta: ordering=["created_at"]
class PostSave(models.Model):
    post=models.ForeignKey(Post,on_delete=models.CASCADE,related_name="saves")
    user=models.ForeignKey(User,on_delete=models.CASCADE,related_name="saved_posts")
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta: unique_together=("post","user")
class JobSave(models.Model):
    job=models.ForeignKey(Job,on_delete=models.CASCADE,related_name="saves")
    user=models.ForeignKey(User,on_delete=models.CASCADE,related_name="saved_jobs")
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta: unique_together=("job","user")
