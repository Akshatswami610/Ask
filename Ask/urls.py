from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from . import views

urlpatterns = [
    path('admin/', admin.site.urls),

    # Home & Auth
    path('', views.index, name='home'),
    path('Ask/', views.index, name='home'),
    path('Ask/login', views.login_user, name='login'),
    path('Ask/logout', views.logoutuser, name="logout"),

    # Chats
    path('Ask/chats/', views.chats, name='chats'),
    path('Ask/chats/<str:username>/', views.chats, name='chat_with'),
    path('Ask/chats/delete/<int:chat_id>/', views.delete_single_message, name='delete_single_message'),
    path('Ask/chats/delete_chat/<int:user_id>/', views.delete_chat_history, name='delete_chat_history'),

    # Posts
    path('Ask/addpost/', views.addpost, name='addpost'),
    path('Ask/delete-post/<int:post_id>/', views.deletepost, name='deletepost'),
    path('Ask/toggle_reaction/<int:post_id>/', views.toggle_reaction, name='toggle_reaction'),
    path("Ask/mark-resolved/<int:post_id>/", views.mark_resolved, name="mark_resolved"),

    # Comments & Reactions
    path("Ask/post/<int:post_id>/comment/", views.add_comment, name="add_comment"),
    path("Ask/post/<int:post_id>/comments/", views.get_comments, name="get_comments"),
    path("Ask/comment/<int:comment_id>/<str:reaction_type>/", views.react_comment, name="react_comment"),
    path('Ask/comment/<int:comment_id>/', views.delete_comment, name='delete_comment'),

    # Profiles
    path('Ask/profile/', views.profile, name='profile'),
    path('Ask/update-bio/', views.update_bio, name='update_bio'),
    path('Ask/viewprofile/<str:username>/', views.viewprofile, name='viewprofile'),

    # Leaderboard & Activity
    path('Ask/leaderboard/', views.leaderboard, name='leaderboard'),
    path('Ask/myactivity/', views.myactivity, name='myactivity'),
    path('Ask/user-interactions/', views.user_interactions, name='user_interactions'),

    # Static pages
    path('Ask/about/', views.about, name='about'),
    path('Ask/team/', views.team, name='team'),
    path('Ask/contact/', views.contact, name='contact'),
]

# Serve static and media files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
