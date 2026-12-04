from enum import Enum


class UserRoles(Enum):
    Moderator = 3      # Действительный role_id роли Moderator в базе
    Administrator = 4  # Действительный role_id роли Administrator в базе
    User = 2           # Действительный role_id роли user/User в базе
