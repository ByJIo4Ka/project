from typing import Optional
from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from pymysql import Connection

from application.services.product_services import ProductService
from infrastructure.db.mySQL import mysql_conn
from interfaces.api.user_deps import require_permission
from domain.roles.permissions import Permissions

router = APIRouter(prefix='/products', tags=['catalog'])

class ProductCreate(BaseModel):
    name: str
    category: str
    description: Optional[str] = None
    price: float = Field(..., gt=0)
    stock: int = Field(default=0, ge=0)

class ProductUpdate(BaseModel):
    name: str
    category: str
    description: Optional[str] = None
    price: float = Field(..., gt=0)
    stock: int = Field(default=0, ge=0)

@router.get('/create_product_form', summary='HTML-форма создания товара')
async def create_product_form():
    return FileResponse('templates/create_product.html')

@router.get('/update_product_form', summary='HTML-форма обновления товара')
async def update_product_form():
    return FileResponse('templates/update_product.html')

@router.get(
    '/get_products',
    summary='Получение всех товаров каталога (с фильтром по названию)',
    dependencies=[Depends(require_permission(Permissions.ProductRead))]
)
async def get_products(
    name: Optional[str] = Query(default=None, description='Фильтр по названию товара'),
    conn: Connection = Depends(mysql_conn)
):
    return {'products': ProductService(conn).get_all_products(name=name)}

@router.post(
    '/create_product',
    summary='Создание товара',
    dependencies=[Depends(require_permission(Permissions.ProductCreate))]
)
async def create_product(product: ProductCreate, conn: Connection = Depends(mysql_conn)):
    created = ProductService(conn).create_product(
        product.name, product.category, product.description, product.price, product.stock
    )
    if created is None:
        raise HTTPException(status_code=500, detail='Failed to create product')
    return created

@router.put(
    '/update_product/{product_id}',
    summary='Обновление товара',
    dependencies=[Depends(require_permission(Permissions.ProductUpdate))]
)
async def update_product(product_id: int, product: ProductUpdate, conn: Connection = Depends(mysql_conn)):
    updated = ProductService(conn).update_product(
        product_id, product.name, product.category, product.description, product.price, product.stock
    )
    if updated is None:
        raise HTTPException(status_code=404, detail='Product not found')
    return updated

@router.delete(
    '/delete_product/{product_id}',
    summary='Удаление товара',
    dependencies=[Depends(require_permission(Permissions.ProductDelete))]
)
async def delete_product(product_id: int, conn: Connection = Depends(mysql_conn)):
    if not ProductService(conn).delete_product(product_id):
        raise HTTPException(status_code=404, detail='Product not found')
    return {'detail': f'Product {product_id} successfully deleted'}
