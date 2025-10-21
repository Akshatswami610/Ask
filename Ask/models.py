from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User
from django.conf import settings

class Post(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("resolved", "Resolved"),
    ]

    post_title = models.CharField(max_length=100)
    category = models.CharField(max_length=50, default="")
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()
    anonymous_post = models.BooleanField(default=False)
    image = models.ImageField(upload_to='Ask/images', default="")
    timestamp = models.DateTimeField(default=timezone.now)

    # ✅ New field for status
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending"
    )

    def __str__(self):
        return self.post_title

    def display_author(self):
        return "Anonymous" if self.anonymous_post else self.author.username


class Chat(models.Model):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sent_messages")
    receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name="received_messages")
    message = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ['timestamp']

    def __str__(self):
        return f"{self.sender.username} -> {self.receiver.username}: {self.message[:30]}"

    def __str__(self):
        return f"{self.sender} -> {self.receiver}: {self.message[:30]}"

class Contact(models.Model):
    id = models.AutoField(primary_key=True)
    name= models.CharField(max_length=50)
    email=models.CharField(max_length=50,default="")
    subject=models.CharField(max_length=50, default="")
    message=models.CharField(default=500)

class Comment(models.Model):
    post = models.ForeignKey(Post, related_name="comments", on_delete=models.CASCADE)
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Comment by {self.author.username} on {self.post.post_title}"

class CommentReaction(models.Model):
    LIKE = 'like'
    DISLIKE = 'dislike'

    REACTION_CHOICES = [
        (LIKE, 'Like'),
        (DISLIKE, 'Dislike'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    comment = models.ForeignKey(Comment, related_name="reactions", on_delete=models.CASCADE)
    reaction_type = models.CharField(max_length=10, choices=REACTION_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'comment', 'reaction_type')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} {self.reaction_type}d comment {self.comment.id}"


class Reaction(models.Model):
    LIKE = 'like'
    DISLIKE = 'dislike'
    SAVE = 'save'

    REACTION_CHOICES = [
        (LIKE, 'Like'),
        (DISLIKE, 'Dislike'),
        (SAVE, 'Save'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    post = models.ForeignKey('Post', related_name='reactions', on_delete=models.CASCADE)
    reaction_type = models.CharField(max_length=10, choices=REACTION_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'post', 'reaction_type')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} {self.reaction_type}d {self.post.post_title}"

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    bio = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f"{self.user.username}'s Profile"

    def calculate_score(self):
        from .models import Post, Reaction, Comment  # avoid circular import

        # Posts authored by user
        posts = Post.objects.filter(author=self.user).count()

        # Likes and Dislikes on user's posts
        likes_received = Reaction.objects.filter(post__author=self.user, reaction_type=Reaction.LIKE).count()
        dislikes_received = Reaction.objects.filter(post__author=self.user, reaction_type=Reaction.DISLIKE).count()

        # Comments received on user's posts
        comments_received = Comment.objects.filter(post__author=self.user).count()


        score = (
                (posts * 5) + (likes_received * 2) - (dislikes_received * 2) + (comments_received * 3)
        )
        return score