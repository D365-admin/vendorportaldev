import pyodbc
from contextlib import contextmanager
from app.core.config import settings          # ← import settings object, not variables
 
pyodbc.pooling = True
 
 
VENDOR_DB_CONNECTION = (
    f"DRIVER={{ODBC Driver 18 for SQL Server}};"
    f"SERVER={settings.VENDOR_DB_SERVER};"
    f"DATABASE={settings.VENDOR_DB_NAME};"
    f"UID={settings.VENDOR_DB_USER};"
    f"PWD={settings.VENDOR_DB_PASSWORD};"
    "TrustServerCertificate=yes;"
    "Encrypt=yes;"
    "Connection Timeout=120;"
)
 
@contextmanager
def get_connection():
    conn = None
    try:
        conn = pyodbc.connect(VENDOR_DB_CONNECTION, timeout=120)
        yield conn
    except Exception as e:
        print(f"[VENDORPORTAL] Connection failed: {e}")  
        raise                                            
    finally:
        if conn:
            conn.close()
 
 
def rows_to_dict(cursor) -> list[dict]:
    """Converts all cursor rows → list of dicts with lowercase keys."""
    if not cursor.description:
        return []
    cols = [col[0].lower() for col in cursor.description]
    return [dict(zip(cols, row)) for row in cursor.fetchall()]
 
 
def row_to_dict(cursor) -> dict | None:
    """Converts single cursor row → dict. Returns None if not found."""
    if not cursor.description:
        return None
    cols = [col[0].lower() for col in cursor.description]
    row  = cursor.fetchone()
    return dict(zip(cols, row)) if row else None
 
