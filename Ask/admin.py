from django.contrib import admin
from .models import Profile, Post, Reaction, Comment, Contact, Chat, CommentReaction
# Register your models here.
admin.site.register(Profile)
admin.site.register(Reaction)
admin.site.register(Post)
admin.site.register(Comment)
admin.site.register(Contact)
admin.site.register(Chat)
admin.site.register(CommentReaction)