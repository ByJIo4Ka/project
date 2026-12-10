from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from pymysql import Connection

from application.services.cart_services import CartService
from infrastructure.db.mySQL import mysql_conn
from interfaces.api.user_deps import require_permission
from domain.roles.permissions import Permissions

router = APIRouter(prefix="/cart", tags=["cart"])


class CartAddItem(BaseModel):
    product_id: int = Field(..., gt=0)
    count: int = Field(default=1, gt=0)


class CartUpdateCount(BaseModel):
    count: int = Field(..., gt=0)


@router.get("/get_cart", summary="Получение корзины текущего пользователя")
async def get_cart(
    user_id: int = Depends(require_permission(Permissions.CartRead)),
    conn: Connection = Depends(mysql_conn)
):
    items = CartService(conn).get_user_cart(user_id)
    return {"user_id": user_id, "items": items}


@router.post("/add_item", summary="Добавление товара в корзину")
async def add_to_cart(
    item: CartAddItem,
    user_id: int = Depends(require_permission(Permissions.CartCreate)),
    conn: Connection = Depends(mysql_conn)
):
    added = CartService(conn).add_item(user_id, item.product_id, item.count)
    if added is None:
        raise HTTPException(status_code=404, detail="Товар не найден")
    return added


@router.put("/update_count/{cart_id}", summary="Изменение количества товара в корзине")
async def update_cart_count(
    cart_id: int,
    data: CartUpdateCount,
    user_id: int = Depends(require_permission(Permissions.CartUpdate)),
    conn: Connection = Depends(mysql_conn)
):
    updated = CartService(conn).update_item_count(user_id, cart_id, data.count)
    if updated is None:
        raise HTTPException(status_code=404, detail="Позиция в корзине не найдена")
    return updated


@router.delete("/delete_item/{cart_id}", summary="Удаление позиции из корзины")
async def delete_from_cart(
    cart_id: int,
    user_id: int = Depends(require_permission(Permissions.CartDelete)),
    conn: Connection = Depends(mysql_conn)
):
    if not CartService(conn).delete_item(user_id, cart_id):
        raise HTTPException(status_code=404, detail="Позиция в корзине не найдена")
    return {"detail": f"Позиция {cart_id} удалена из корзины"}
