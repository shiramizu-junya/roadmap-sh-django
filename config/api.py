from ninja import NinjaAPI

from accounts.api import router as auth_router
from blog.api import router as posts_router
from config.clock import router as clock_router
from lab.api import router as lab_router
from shop.api import cart_router, order_router
from shop.api import router as products_router

api = NinjaAPI()

# アプリごとの Router を、URL の頭を決めて差し込む
api.add_router("/posts", posts_router, tags=["posts"])
api.add_router("/auth", auth_router, tags=["auth"])
api.add_router("/products", products_router, tags=["products"])
api.add_router("/cart", cart_router, tags=["cart"])
api.add_router("/orders", order_router, tags=["orders"])
api.add_router("/clock", clock_router, tags=["clock"])
api.add_router("/lab", lab_router, tags=["lab"])
