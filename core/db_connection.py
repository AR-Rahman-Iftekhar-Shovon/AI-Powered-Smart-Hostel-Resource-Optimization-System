import mysql.connector
from mysql.connector import Error

try:
    from core.config import DB_CONFIG
except ModuleNotFoundError:
    try:
        from config import DB_CONFIG
    except ModuleNotFoundError:
        DB_CONFIG = None

def create_connection():
    """
    Create a database connection to MySQL
    Returns connection object if successful, None otherwise
    """
    if DB_CONFIG is None:
        print("core/config.py not found!")
        print("Copy core/config.py.example to core/config.py and add your MySQL password")
        return None

    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        
        if connection.is_connected():
            print("Successfully connected to MySQL database")
            return connection
            
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        return None

def close_connection(connection):
    """
    Close database connection
    """
    if connection and connection.is_connected():
        connection.close()
        print("Database connection closed")

# Test the connection
if __name__ == "__main__":
    conn = create_connection()
    if conn:
        close_connection(conn)