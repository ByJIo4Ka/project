from fastapi import APIRouter
from .user_router import router as user_router
from .menu_router import router as menu_router
from .role_router import router as role_router
from .product_router import router as product_router
from .cart_router import router as cart_router
from .vacancy_router import router as vacancy_router
from .group_router import router as group_router
from .file_router import router as file_router

router = APIRouter(prefix="/api")
router.include_router(user_router, tags=["user"])
router.include_router(menu_router, tags=["menu"])
router.include_router(role_router, tags=["roles"])
router.include_router(product_router, tags=["catalog"])
router.include_router(cart_router, tags=["cart"])
router.include_router(vacancy_router, tags=["vacancies"])
router.include_router(group_router, tags=["groups"])
router.include_router(file_router, tags=["files"])
