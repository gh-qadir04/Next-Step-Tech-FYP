from rest_framework import serializers
from .models import *
def person(u,request=None):
    p=getattr(u,"professional",None)
    avatar=u.avatar_data or None
    return {"id":u.id,"name":u.name,"role":u.role,"company":u.company,"bio":u.bio,"avatar_url":avatar,
    "headline":p.headline if p else "","skills":p.skill_list if p else [],"experience":p.experience if p else "",
    "portfolio_url":p.portfolio_url if p else "","location":p.location if p else "",
    "endorsements":u.endorsements_received.count(),"recommendations":u.recommendations_received.count()}
class ProfileSerializer(serializers.ModelSerializer):
    skill_list=serializers.ReadOnlyField()
    class Meta: model=ProfessionalProfile; fields=["headline","skills","skill_list","experience","portfolio_url","location"]
class JobSerializer(serializers.ModelSerializer):
    posted_by_name=serializers.CharField(source="posted_by.name",read_only=True)
    applications_count=serializers.SerializerMethodField()
    def get_applications_count(self,o): return o.applications.count()
    class Meta: model=Job; fields="__all__"; read_only_fields=["id","posted_by","created_at"]
class PostSerializer(serializers.ModelSerializer):
    author_name=serializers.CharField(source="author.name",read_only=True)
    author_role=serializers.CharField(source="author.role",read_only=True)
    author_headline=serializers.SerializerMethodField(); author_avatar=serializers.SerializerMethodField()
    def get_author_headline(self,o):
        p=getattr(o.author,"professional",None); return p.headline if p else ""
    def get_author_avatar(self,o): return o.author.avatar_data or None
    media_url=serializers.CharField(source="media_data",read_only=True)
    likes_count=serializers.SerializerMethodField(); liked=serializers.SerializerMethodField()
    saves_count=serializers.SerializerMethodField(); saved=serializers.SerializerMethodField()
    comments=serializers.SerializerMethodField()
    def get_likes_count(self,o): return o.likes.count()
    def get_liked(self,o):
        u=self.context.get("user"); return bool(u and o.likes.filter(user=u).exists())
    def get_saves_count(self,o): return o.saves.count()
    def get_saved(self,o):
        u=self.context.get("user"); return bool(u and o.saves.filter(user=u).exists())
    def get_comments(self,o): return [{"id":c.id,"author":c.author_id,"author_name":c.author.name,"author_avatar":c.author.avatar_data or None,"text":c.text,"created_at":c.created_at} for c in o.comments.all()]
    class Meta: model=Post; fields=["id","author","author_name","author_role","author_headline","author_avatar","text","media_type","media_url","created_at","location","shares_count","likes_count","liked","saves_count","saved","comments"]; read_only_fields=["id","author","created_at"]
