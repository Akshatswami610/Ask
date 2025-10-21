from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from .models import Post, Profile, Reaction, Comment, Contact, CommentReaction, Chat
from django.core.serializers.json import DjangoJSONEncoder
from django.views.decorators.http import require_POST, require_http_methods
import json
from django.http import JsonResponse, HttpResponseForbidden
from django.views.decorators.csrf import csrf_protect
from django.contrib.auth.models import User
from django.urls import reverse
from django.db.models import Q


@login_required
def index(request):
    posts = Post.objects.all().order_by('-timestamp')

    posts_list = []
    for post in posts:
        posts_list.append({
            'id': post.id,
            'author': post.display_author(),
            'created_at': post.timestamp.isoformat(),
            'title': post.post_title,
            'content': post.content,
            'image': post.image.url if post.image else None,
            'likes_count': post.reactions.filter(reaction_type=Reaction.LIKE).count(),
            'dislikes_count': post.reactions.filter(reaction_type=Reaction.DISLIKE).count(),
            'comments_count': Comment.objects.filter(post=post).count(),
            'category': post.category or 'General',
        })

    context = {
        'posts_data': json.dumps(posts_list, cls=DjangoJSONEncoder),
    }
    return render(request, 'ask/index.html', context)


def login_user(request):
    if request.method == 'POST':
        loginusername = request.POST['username']
        loginpassword = request.POST['password']
        user = authenticate(username=loginusername, password=loginpassword)

        if user is not None:
            login(request, user)
            return redirect('home')
        else:
            messages.error(request, 'Invalid credentials.')
            return redirect('login')

    return render(request, 'ask/login.html')


@login_required
def logoutuser(request):
    logout(request)
    return redirect('login')


@login_required
def addpost(request):
    if request.method == "POST":
        try:
            post_title = request.POST.get("title")
            category = request.POST.get("category")
            content = request.POST.get("content")
            image = request.FILES.get('image')
            anonymous_post = request.POST.get("post_anonymously") == "true"

            if not post_title or not content:
                return JsonResponse({"status": "error", "message": "Title and content are required."}, status=400)

            post = Post.objects.create(
                post_title=post_title,
                category=category,
                author=request.user,
                content=content,
                anonymous_post=anonymous_post,
                image=image
            )

            return JsonResponse({
                "status": "success",
                "message": "Post saved successfully!",
                "post_id": post.id
            })
        except Exception as e:
            return JsonResponse({"status": "error", "message": str(e)}, status=500)

    return JsonResponse({"status": "error", "message": "Invalid request"})


@login_required
def chats(request, username=None):
    if username:
        if username == request.user.username:
            messages.info(request, "You cannot open a chat with yourself.")
            return redirect("/Ask/chats/")

        other_user = get_object_or_404(User, username=username)

        messages_qs = Chat.objects.filter(
            (Q(sender=request.user, receiver=other_user) |
             Q(sender=other_user, receiver=request.user))
        ).order_by("timestamp")

        all_users = User.objects.exclude(id=request.user.id)

        return render(request, "ask/chats.html", {
            "chat_user": other_user,
            "messages": messages_qs,
            "all_users": all_users,
        })

    chats_qs = Chat.objects.filter(
        Q(sender=request.user) | Q(receiver=request.user)
    ).order_by("-timestamp")

    partners = []
    seen = set()
    for chat in chats_qs:
        other = chat.receiver if chat.sender_id == request.user.id else chat.sender
        if other.id in seen:
            continue
        seen.add(other.id)
        partners.append({
            "user": other,
            "last_message": chat.message,
            "timestamp": chat.timestamp,
        })

    all_users = User.objects.exclude(id=request.user.id)

    return render(request, "ask/chats.html", {
        "chat_partners": partners,
        "all_users": all_users,
        "chat_user": None
    })


@login_required
def leaderboard(request):
    users = User.objects.all()
    leaderboard_data = []

    for user in users:
        if hasattr(user, 'profile'):
            comments_received = Comment.objects.filter(post__author=user).count()
            leaderboard_data.append({
                'username': user.username,
                'score': user.profile.calculate_score(),
                'comments_received': comments_received,
                'posts_count': user.post_set.count(),
                'likes_received': Reaction.objects.filter(post__author=user, reaction_type=Reaction.LIKE).count()
            })

    leaderboard_data.sort(key=lambda x: x['score'], reverse=True)

    current_user_comments = Comment.objects.filter(post__author=request.user).count()
    current_user_likes = Reaction.objects.filter(post__author=request.user, reaction_type=Reaction.LIKE).count()

    context = {
        'leaderboard': leaderboard_data,
        'current_user_comments': current_user_comments,
        'current_user_likes': current_user_likes
    }
    return render(request, 'ask/leaderboard.html', context)


@login_required
def profile(request):
    user = request.user
    bio = Profile.objects.filter(user=user).values_list('bio', flat=True).first()
    count = Post.objects.filter(author=user).count()
    posts = Post.objects.filter(author=user).order_by('-timestamp')

    liked_posts = set(
        Reaction.objects.filter(user=user, reaction_type=Reaction.LIKE).values_list('post_id', flat=True)
    )
    disliked_posts = set(
        Reaction.objects.filter(user=user, reaction_type=Reaction.DISLIKE).values_list('post_id', flat=True)
    )
    saved_posts = set(
        Reaction.objects.filter(user=user, reaction_type=Reaction.SAVE).values_list('post_id', flat=True)
    )

    posts_list = []
    for post in posts:
        posts_list.append({
            'id': post.id,
            'author': post.display_author(),
            'created_at': post.timestamp.isoformat(),
            'title': post.post_title,
            'content': post.content,
            'image': post.image.url if post.image else None,
            'category': post.category or 'General',
            'status': getattr(post, 'status', 'pending'),
            'likes_count': post.reactions.filter(reaction_type=Reaction.LIKE).count(),
            'dislikes_count': post.reactions.filter(reaction_type=Reaction.DISLIKE).count(),
            'comments_count': Comment.objects.filter(post=post).count(),
            'liked': post.id in liked_posts,
            'disliked': post.id in disliked_posts,
            'saved': post.id in saved_posts,
        })

    context = {
        'username': user.username,
        'email': user.email,
        'last_login': user.last_login,
        'bio': bio,
        'count': count,
        'posts_data': posts_list,
        'liked_posts': liked_posts,
        'disliked_posts': disliked_posts,
        'saved_posts': saved_posts,
    }
    return render(request, 'ask/profile.html', context)


@csrf_protect
@login_required
@require_http_methods(["POST"])
def toggle_reaction(request, post_id):
    try:
        post = get_object_or_404(Post, id=post_id)
        data = json.loads(request.body)
        action = data.get('action')

        if action not in [Reaction.LIKE, Reaction.DISLIKE, Reaction.SAVE]:
            return JsonResponse({'status': 'error', 'message': 'Invalid action'}, status=400)

        replaced = False
        if action == Reaction.LIKE:
            removed = Reaction.objects.filter(user=request.user, post=post, reaction_type=Reaction.DISLIKE).delete()
            if removed[0] > 0:
                replaced = True
        elif action == Reaction.DISLIKE:
            removed = Reaction.objects.filter(user=request.user, post=post, reaction_type=Reaction.LIKE).delete()
            if removed[0] > 0:
                replaced = True

        reaction, created = Reaction.objects.get_or_create(
            user=request.user, post=post, reaction_type=action
        )

        if not created:
            reaction.delete()
            active = False
            message = f"{action.capitalize()} removed"
        else:
            active = True
            if replaced:
                prev = "dislike" if action == Reaction.LIKE else "like"
                message = f"{action.capitalize()} added and {prev} removed"
            else:
                message = f"{action.capitalize()} added"

        likes_count = post.reactions.filter(reaction_type=Reaction.LIKE).count()
        dislikes_count = post.reactions.filter(reaction_type=Reaction.DISLIKE).count()
        saves_count = post.reactions.filter(reaction_type=Reaction.SAVE).count()

        return JsonResponse({
            'status': 'success',
            'active': active,
            'message': message,
            'likes_count': likes_count,
            'dislikes_count': dislikes_count,
            'saves_count': saves_count,
        })

    except json.JSONDecodeError:
        return JsonResponse({'status': 'error', 'message': 'Invalid JSON data'}, status=400)
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)


@login_required
@require_http_methods(["GET"])
def user_interactions(request):
    try:
        liked_posts = Reaction.objects.filter(user=request.user, reaction_type=Reaction.LIKE).values_list('post_id', flat=True)
        disliked_posts = Reaction.objects.filter(user=request.user, reaction_type=Reaction.DISLIKE).values_list('post_id', flat=True)
        saved_posts = Reaction.objects.filter(user=request.user, reaction_type=Reaction.SAVE).values_list('post_id', flat=True)

        return JsonResponse({
            'status': 'success',
            'liked_posts': list(liked_posts),
            'disliked_posts': list(disliked_posts),
            'saved_posts': list(saved_posts),
        })
    except Exception:
        return JsonResponse({'status': 'error', 'message': 'Failed to load user interactions'}, status=500)


@login_required
def update_bio(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body.decode('utf-8'))
            bio = data.get('bio', '').strip()

            if len(bio) > 300:
                return JsonResponse({'success': False, 'error': 'Bio is too long'}, status=400)

            profile = request.user.profile
            profile.bio = bio
            profile.save()

            return JsonResponse({'success': True, 'bio': profile.bio})
        except json.JSONDecodeError:
            return JsonResponse({'success': False, 'error': 'Invalid JSON'}, status=400)
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)
    return JsonResponse({'success': False, 'error': 'Invalid request'}, status=400)


@login_required
@require_POST
def deletepost(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    if post.author != request.user and not request.user.is_superuser:
        return JsonResponse({'status': 'error', 'message': 'Unauthorized action'}, status=403)

    post_title = post.post_title
    post.delete()

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'status': 'success', 'message': f'Post "{post_title}" deleted successfully'})

    messages.success(request, f'Post "{post_title}" deleted successfully')
    return redirect('mypost')


@login_required
def viewprofile(request, username):
    user = get_object_or_404(User, username=username)
    posts = Post.objects.filter(author=user).order_by('-timestamp')[:3]

    liked_posts = set(
        Reaction.objects.filter(user=user, reaction_type=Reaction.LIKE).values_list('post_id', flat=True)
    )
    disliked_posts = set(
        Reaction.objects.filter(user=user, reaction_type=Reaction.DISLIKE).values_list('post_id', flat=True)
    )
    saved_posts = set(
        Reaction.objects.filter(user=user, reaction_type=Reaction.SAVE).values_list('post_id', flat=True)
    )

    posts_list = []
    for post in posts:
        posts_list.append({
            'id': post.id,
            'author': post.display_author(),
            'created_at': post.timestamp.isoformat(),
            'title': post.post_title,
            'content': post.content,
            'image': post.image.url if post.image else None,
            'category': post.category or 'General',
            'status': getattr(post, 'status', 'pending'),
            'likes_count': post.reactions.filter(reaction_type=Reaction.LIKE).count(),
            'dislikes_count': post.reactions.filter(reaction_type=Reaction.DISLIKE).count(),
            'comments_count': Comment.objects.filter(post=post).count(),
            'liked': post.id in liked_posts,
            'disliked': post.id in disliked_posts,
            'saved': post.id in saved_posts,
        })

    context = {
        'username': user.username,
        'bio': getattr(user.profile, 'bio', None),
        'posts_data': posts_list,
        'liked_posts': liked_posts,
        'disliked_posts': disliked_posts,
        'saved_posts': saved_posts,
    }

    return render(request, 'ask/viewprofile.html', context)


def about(request):
    return render(request, 'ask/about.html')


def team(request):
    return render(request, 'ask/team.html')


def contact(request):
    if request.method == "POST":
        name = request.POST.get('name', '')
        email = request.POST.get('email', '')
        subject = request.POST.get('subject', '')
        message = request.POST.get('message', '')

        contact = Contact(name=name, email=email, subject=subject, message=message)
        contact.save()

        return redirect(reverse('contact') + '?success=1')

    success = request.GET.get('success') == '1'
    if request.user.is_authenticated:
        full_name = f"{request.user.first_name} {request.user.last_name}".strip()
        email = request.user.email
    else:
        full_name = ''
        email = ''

    return render(request, 'ask/contact.html', {
        'full_name': full_name,
        'email': email,
        'success': success
    })


@login_required
def myactivity(request):
    user = request.user

    # Liked posts
    liked_posts = Post.objects.filter(
        reactions__user=user,
        reactions__reaction_type=Reaction.LIKE
    ).order_by('-reactions__created_at').distinct()
    liked_posts_data = [
        {
            "id": post.id,
            "title": post.post_title,
            "content": post.content,
            "created_at": post.timestamp,
            "author": post.display_author(),
            "category": post.category,
            "image": post.image.url if post.image else None,
            "likes": post.reactions.filter(reaction_type=Reaction.LIKE).count(),
            "dislikes": post.reactions.filter(reaction_type=Reaction.DISLIKE).count(),
            "comments": post.comments.count(),
        }
        for post in liked_posts
    ]

    # Saved posts
    saved_posts = Post.objects.filter(
        reactions__user=user,
        reactions__reaction_type=Reaction.SAVE
    ).order_by('-reactions__created_at').distinct()
    saved_posts_data = [
        {
            "id": post.id,
            "title": post.post_title,
            "content": post.content,
            "created_at": post.timestamp,
            "author": post.display_author(),
            "category": post.category,
            "image": post.image.url if post.image else None,
            "likes": post.reactions.filter(reaction_type=Reaction.LIKE).count(),
            "dislikes": post.reactions.filter(reaction_type=Reaction.DISLIKE).count(),
            "comments": post.comments.count(),
        }
        for post in saved_posts
    ]

    # Posts where the user has commented
    commented_posts = Post.objects.filter(
        comments__author=user
    ).order_by('-comments__created_at').distinct()
    commented_posts_data = [
        {
            "id": post.id,
            "title": post.post_title,
            "content": post.content,
            "created_at": post.timestamp,
            "author": post.display_author(),
            "category": post.category,
            "image": post.image.url if post.image else None,
            "likes": post.reactions.filter(reaction_type=Reaction.LIKE).count(),
            "dislikes": post.reactions.filter(reaction_type=Reaction.DISLIKE).count(),
            "comments": post.comments.count(),
        }
        for post in commented_posts
    ]

    context = {
        "liked_posts_data": json.dumps(liked_posts_data, default=str),
        "saved_posts_data": json.dumps(saved_posts_data, default=str),
        "commented_posts_data": json.dumps(commented_posts_data, default=str),
    }
    return render(request, "ask/myactivity.html", context)

# ------------------ COMMENTS ------------------ #

@login_required
@require_POST
def add_comment(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    content = request.POST.get("content", "").strip()

    if not content:
        return JsonResponse({"error": "Comment cannot be empty"}, status=400)

    comment = Comment.objects.create(
        post=post,
        author=request.user,
        content=content
    )
    return JsonResponse({
        "status": "success",
        "id": comment.id,
        "author": request.user.username,
        "content": comment.content,
        "created_at": comment.created_at
    })

@login_required
def react_comment(request, comment_id, reaction_type):
    comment = get_object_or_404(Comment, id=comment_id)

    if reaction_type not in [CommentReaction.LIKE, CommentReaction.DISLIKE]:
        return JsonResponse({"status": "error", "message": "Invalid reaction"}, status=400)

    # Remove opposite reaction
    opposite_type = CommentReaction.DISLIKE if reaction_type == CommentReaction.LIKE else CommentReaction.LIKE
    CommentReaction.objects.filter(user=request.user, comment=comment, reaction_type=opposite_type).delete()

    # Toggle reaction
    reaction, created = CommentReaction.objects.get_or_create(
        user=request.user,
        comment=comment,
        reaction_type=reaction_type
    )
    if not created:
        reaction.delete()
        active = False
        message = f"{reaction_type.capitalize()} removed"
    else:
        active = True
        message = f"{reaction_type.capitalize()} added"

    return JsonResponse({
        "status": "success",
        "active": active,
        "likes_count": comment.reactions.filter(reaction_type=CommentReaction.LIKE).count(),
        "dislikes_count": comment.reactions.filter(reaction_type=CommentReaction.DISLIKE).count(),
        "message": message
    })

@login_required
def get_comments(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    comments = Comment.objects.filter(post=post).order_by("-created_at")

    data = [
        {
            "id": comment.id,
            "author": comment.author.username,
            "content": comment.content,
            "created_at": comment.created_at,
            "likes": comment.reactions.filter(reaction_type=CommentReaction.LIKE).count(),
            "dislikes": comment.reactions.filter(reaction_type=CommentReaction.DISLIKE).count(),
            "can_delete": comment.author == request.user,  # <-- Add this field
        }
        for comment in comments
    ]

    return JsonResponse({"comments": data})


@login_required
@require_POST
def delete_comment(request, comment_id):
    comment = get_object_or_404(Comment, id=comment_id)

    if comment.author != request.user and not request.user.is_superuser:
        return JsonResponse({'status': 'error', 'message': 'Unauthorized'}, status=403)

    comment.delete()
    return JsonResponse({'status': 'success', 'message': 'Comment deleted successfully'})

@require_POST
@login_required
def mark_resolved(request, post_id):
    try:
        post = Post.objects.get(id=post_id, author=request.user)  # only author can resolve
        post.status = "resolved"
        post.save(update_fields=["status"])
        return JsonResponse({"status": "success", "message": "Post marked as resolved!"})
    except Post.DoesNotExist:
        return JsonResponse({"status": "error", "message": "Post not found"}, status=404)

@login_required
@require_POST
def delete_single_message(request, chat_id):
    chat = get_object_or_404(Chat, id=chat_id)

    # Only sender (or admin) can delete
    if chat.sender != request.user and not request.user.is_staff:
        return HttpResponseForbidden("You are not allowed to delete this message.")

    chat.delete()

    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        return JsonResponse({"success": True, "message": "Message deleted."})
    return redirect("ask/chats.html")

@login_required
@require_POST
def delete_chat_history(request, user_id):
    other_user = get_object_or_404(User, id=user_id)

    # Delete all messages between current user and this user
    Chat.objects.filter(
        Q(sender=request.user, receiver=other_user) |
        Q(sender=other_user, receiver=request.user)
    ).delete()

    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        return JsonResponse({"success": True, "message": "All chats deleted."})
    return redirect("ask/chats.html")
