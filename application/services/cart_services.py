from typing import Optional
import pymysql
from pymysql import Connection


class CartService:
    def __init__(self, conn: Connection):
        self.connection = conn

    def get_user_cart(self, user_id: int) -> list:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        sql = (
            "SELECT c.cart_id, c.user_id, c.product_id, c.count, "
            "p.name AS product_name, p.category, p.price, (p.price * c.count) AS total_price "
            "FROM Cart c INNER JOIN products p ON c.product_id = p.product_id "
            "WHERE c.user_id = %s ORDER BY c.cart_id ASC"
        )
        cursor.execute(sql, (user_id,))
        items = cursor.fetchall()
        cursor.close()
        return list(items)

    def add_item(self, user_id: int, product_id: int, count: int = 1) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute("SELECT product_id FROM products WHERE product_id = %s", (product_id,))
        if not cursor.fetchone():
            cursor.close()
            return None

        cursor.execute(
            "SELECT cart_id, count FROM Cart WHERE user_id = %s AND product_id = %s LIMIT 1",
            (user_id, product_id),
        )
        existing = cursor.fetchone()
        if existing:
            new_count = existing["count"] + count
            cursor.execute("UPDATE Cart SET count = %s WHERE cart_id = %s", (new_count, existing["cart_id"]))
            cart_id = existing["cart_id"]
        else:
            cursor.execute(
                "INSERT INTO Cart (user_id, product_id, count) VALUES (%s, %s, %s)",
                (user_id, product_id, count),
            )
            cart_id = cursor.lastrowid

        self.connection.commit()
        cursor.execute("SELECT * FROM Cart WHERE cart_id = %s", (cart_id,))
        row = cursor.fetchone()
        cursor.close()
        return row

    def update_item_count(self, user_id: int, cart_id: int, count: int) -> Optional[dict]:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute(
            "UPDATE Cart SET count = %s WHERE cart_id = %s AND user_id = %s",
            (count, cart_id, user_id),
        )
        self.connection.commit()
        cursor.execute("SELECT * FROM Cart WHERE cart_id = %s AND user_id = %s", (cart_id, user_id))
        row = cursor.fetchone()
        cursor.close()
        return row

    def delete_item(self, user_id: int, cart_id: int) -> bool:
        cursor = self.connection.cursor(cursor=pymysql.cursors.DictCursor)
        cursor.execute("DELETE FROM Cart WHERE cart_id = %s AND user_id = %s", (cart_id, user_id))
        self.connection.commit()
        deleted = cursor.rowcount > 0
        cursor.close()
        return deleted
