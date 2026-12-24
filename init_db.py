import pymysql

connection = pymysql.connect(
    host="localhost",
    user="root",
    password="admin",
    charset="utf8mb4",
    autocommit=True
)

try:
    with connection.cursor() as cursor:
        cursor.execute(
            "CREATE DATABASE IF NOT EXISTS primer_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
        )
        print("База данных primer_db успешно создана!")

        cursor.execute("USE primer_db;")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id serial primary key,
                user_first_name varchar(255) not null,
                user_last_name varchar(255) not null,
                user_login varchar(255) not null,
                user_email varchar(255) not null,
                user_password_hash varchar(255) not null
            );
        """)
        print("Таблица users успешно создана!")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS `groups` (
                id serial primary key,
                name varchar(255) not null,
                description text
            );
        """)
        print("Таблица groups успешно создана!")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_groups (
                group_id bigint unsigned not null,
                user_id bigint unsigned not null,
                primary key (group_id, user_id),
                foreign key (group_id) references `groups`(id) on delete cascade,
                foreign key (user_id) references users(user_id) on delete cascade
            );
        """)
        print("Таблица user_groups успешно создана!")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_files (
                id int auto_increment primary key,
                file_name varchar(255) not null,
                file_path varchar(500) not null,
                user_id bigint unsigned not null,
                foreign key (user_id) references users(user_id) on delete cascade
            );
        """)
        print("Таблица user_files успешно создана!")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS file_links (
                id int auto_increment primary key,
                link_uuid varchar(36) not null unique,
                file_id int not null,
                is_one_time boolean not null default false,
                downloads_count int not null default 0,
                foreign key (file_id) references user_files(id) on delete cascade
            );
        """)
        print("Таблица file_links успешно создана!")
finally:
    connection.close()
