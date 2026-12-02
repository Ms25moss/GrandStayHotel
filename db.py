
import os
import mysql.connector

def get_db_connection():
    connection = mysql.connector.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        user=os.environ.get("DB_USER", "root"),
        password=os.environ.get("DB_PASSWORD", ""),
        database=os.environ.get("DB_NAME", "grand_stay_hotel"),
        port=int(os.environ.get("DB_PORT", 4000)),
        ssl_ca=os.environ.get("DB_SSL_CA"),
        ssl_verify_cert=True if os.environ.get("DB_SSL_CA") else False
    )
    return connection
