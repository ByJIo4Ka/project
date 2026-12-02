from typing import Optional
import pymysql
from pymysql import Connection

class ProductService:
    def __init__(self, conn: Connection):
        self.connection = conn

    def get_product_by_id(self, product_id: int) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute('SELECT * FROM products WHERE product_id = %s', (product_id,))
        product = cursor.fetchone()
        cursor.close()
        return product

    def get_all_products(self, name: Optional[str] = None) -> list:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        if name:
            pattern = '%' + name + '%'
            cursor.execute('SELECT * FROM products WHERE name LIKE %s ORDER BY product_id ASC', (pattern,))
        else:
            cursor.execute('SELECT * FROM products ORDER BY product_id ASC')
        products = cursor.fetchall()
        cursor.close()
        return list(products)

    def create_product(self, name: str, category: str, description: Optional[str], price: float, stock: int) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute('INSERT INTO products (name, category, description, price, stock) VALUES (%s, %s, %s, %s, %s)', (name, category, description, price, stock))
        self.connection.commit()
        new_id = cursor.lastrowid
        cursor.close()
        return self.get_product_by_id(new_id)

    def update_product(self, product_id: int, name: str, category: str, description: Optional[str], price: float, stock: int) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute('UPDATE products SET name = %s, category = %s, description = %s, price = %s, stock = %s WHERE product_id = %s', (name, category, description, price, stock, product_id))
        self.connection.commit()
        cursor.close()
        return self.get_product_by_id(product_id)

    def delete_product(self, product_id: int) -> bool:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute('DELETE FROM products WHERE product_id = %s', (product_id,))
        self.connection.commit()
        deleted = cursor.rowcount > 0
        cursor.close()
        return deleted
