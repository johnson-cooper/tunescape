from flask_login import UserMixin
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash

mysql = MySQL()

class User(UserMixin):
    def __init__(self, id, username, email, password_hash=None, profile_picture=None, description=None):
        self.id = id
        self.username = username
        self.email = email
        self.password_hash = password_hash
        self.profile_picture = profile_picture
        self.description = description

    @staticmethod
    def get_by_id(user_id):
        cur = mysql.connection.cursor()
        cur.execute("SELECT id, username, email, password, profile_picture, description FROM users WHERE id = %s", (user_id,))
        user = cur.fetchone()
        if user:
            return User(*user)
        return None

    @staticmethod
    def get_by_username(username):
        cur = mysql.connection.cursor()
        cur.execute("SELECT id, username, email, password, profile_picture, description FROM users WHERE username = %s", (username,))
        user = cur.fetchone()
        if user:
            return User(*user)
        return None

    @staticmethod
    def create(username, email, password):
        password_hash = generate_password_hash(password)
        cur = mysql.connection.cursor()
        cur.execute("INSERT INTO users (username, email, password) VALUES (%s, %s, %s)", (username, email, password_hash))
        mysql.connection.commit()
        user_id = cur.lastrowid
        return User(user_id, username, email, password_hash)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def save(self):
        cur = mysql.connection.cursor()
        cur.execute("""
            UPDATE users
            SET username = %s, email = %s, profile_picture = %s, description = %s
            WHERE id = %s
        """, (self.username, self.email, self.profile_picture, self.description, self.id))
        mysql.connection.commit()
