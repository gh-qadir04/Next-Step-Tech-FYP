from rest_framework import serializers
from django.utils import timezone
from datetime import timedelta
from .models import *
def person(u,request=None):
    p=getattr(u,"professional",None)
    avatar=u.avatar_data if u.avatar_data and len(u.avatar_data)<300000 else None
    online=bool(getattr(u,"last_seen",None) and u.last_seen>timezone.now()-timedelta(minutes=5))
    return {"id":u.id,"is_online":online,"last_seen":getattr(u,"last_seen",None),"name":u.name,"role":u.role,"company":u.company,"bio":u.bio,"avatar_url":avatar,
    "headline":p.headline if p else "","skills":p.skill_list if p else [],"experience":p.experience if p else "",
    "portfolio_url":p.portfolio_url if p else "","location":p.location if p else "",
    "endorsements":getattr(u,"endorsements_count",None) if getattr(u,"endorsements_count",None) is not None else u.endorsements_received.count(),"recommendations":getattr(u,"recommendations_count",None) if getattr(u,"recommendations_count",None) is not None else u.recommendations_received.count()}
class ProfileSerializer(serializers.ModelSerializer):
    skill_list=serializers.ReadOnlyField()
    class Meta: model=ProfessionalProfile; fields=["headline","skills","skill_list","experience","portfolio_url","location"]
class JobSerializer(serializers.ModelSerializer):
    posted_by_name=serializers.CharField(source="posted_by.name",read_only=True)
    applications_count=serializers.SerializerMethodField()
    def get_applications_count(self,o): return getattr(o,"applications_count_ann",None) if getattr(o,"applications_count_ann",None) is not None else o.applications.count()
    class Meta: model=Job; fields="__all__"; read_only_fields=["id","posted_by","created_at"]
class PostSerializer(serializers.ModelSerializer):
    author_name=serializers.CharField(source="author.name",read_only=True)
    author_role=serializers.CharField(source="author.role",read_only=True)
    author_headline=serializers.SerializerMethodField(); author_avatar=serializers.SerializerMethodField()
    def get_author_headline(self,o):
        p=getattr(o.author,"professional",None); return p.headline if p else ""
    def get_author_avatar(self,o):
        a=o.author.avatar_data; return a if a and len(a)<300000 else None
    media_url=serializers.CharField(source="media_data",read_only=True)
    likes_count=serializers.SerializerMethodField(); liked=serializers.SerializerMethodField()
    saves_count=serializers.SerializerMethodField(); saved=serializers.SerializerMethodField()
    comments=serializers.SerializerMethodField()
    reactions=serializers.SerializerMethodField(); my_reaction=serializers.SerializerMethodField()
    reposts_count=serializers.SerializerMethodField(); repost_of_detail=serializers.SerializerMethodField()
    def get_reactions(self,o):
        out={}
        for l in o.likes.all(): out[l.reaction]=out.get(l.reaction,0)+1
        return out
    def get_my_reaction(self,o):
        u=self.context.get("user")
        if not u: return None
        for l in o.likes.all():
            if l.user_id==u.id: return l.reaction
        return None
    def get_reposts_count(self,o): return getattr(o,"reposts_count_ann",None) if getattr(o,"reposts_count_ann",None) is not None else o.reposts.count()
    def get_repost_of_detail(self,o):
        r=o.repost_of
        if not r: return None
        return {"id":r.id,"author":r.author_id,"author_name":r.author.name,"text":r.text,"media_type":r.media_type,"media_url":r.media_data,"location":r.location,"created_at":r.created_at}
    def get_likes_count(self,o): return getattr(o,"likes_count_ann",None) if getattr(o,"likes_count_ann",None) is not None else len(o.likes.all())
    def get_liked(self,o):
        if getattr(o,"liked_flag",None) is not None: return bool(o.liked_flag)
        u=self.context.get("user"); return bool(u and any(l.user_id==u.id for l in o.likes.all()))
    def get_saves_count(self,o): return getattr(o,"saves_count_ann",None) if getattr(o,"saves_count_ann",None) is not None else len(o.saves.all())
    def get_saved(self,o):
        if getattr(o,"saved_flag",None) is not None: return bool(o.saved_flag)
        u=self.context.get("user"); return bool(u and any(s.user_id==u.id for s in o.saves.all()))
    def get_comments(self,o): return [{"id":c.id,"author":c.author_id,"author_name":c.author.name,"author_avatar":c.author.avatar_data if c.author.avatar_data and len(c.author.avatar_data)<300000 else None,"text":c.text,"created_at":c.created_at} for c in o.comments.all()]
    class Meta: model=Post; fields=["id","author","author_name","author_role","author_headline","author_avatar","text","media_type","media_url","created_at","location","shares_count","views_count","likes_count","liked","saves_count","saved","comments","reactions","my_reaction","reposts_count","repost_of","repost_of_detail"]; read_only_fields=["id","author","created_at"]
