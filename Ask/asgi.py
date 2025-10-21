import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack

# 1️⃣ Make sure settings are loaded first
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "Ask.settings")

# 2️⃣ Load Django ASGI app
django_asgi_app = get_asgi_application()

# 3️⃣ Import routing only AFTER settings are loaded
import Ask.routing

# 4️⃣ Combine HTTP & WebSocket
application = ProtocolTypeRouter({
    "http": django_asgi_app,
    "websocket": AuthMiddlewareStack(
        URLRouter(
            Ask.routing.websocket_urlpatterns
        )
    ),
})
