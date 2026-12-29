from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Generator

import pyodbc

from app.core.config import settings


pyodbc.pooling = True


def _build_connection_string(
    server: str,
    database: str,
    username: str,
    password: str,
    driver: str = "ODBC Driver 18 for SQL Server",
) -> str:
    return (
        f"DRIVER={{{driver}}};"
        f"SERVER={server};"
        f"DATABASE={database};"
        f"UID={username};"
        f"PWD={password};"
        "Encrypt=yes;"
        "TrustServerCertificate=yes;"
        "Connection Timeout=30;"
    )


@contextmanager
def get_connection() -> Generator[
    pyodbc.Connection,
    None,
    None,
]:
    """Primary Vendor Portal database connection."""

    connection: pyodbc.Connection | None = None

    try:
        connection = pyodbc.connect(
            _build_connection_string(
                server=settings.VENDOR_DB_SERVER,
                database=settings.VENDOR_DB_NAME,
                username=settings.VENDOR_DB_USER,
                password=settings.VENDOR_DB_PASSWORD,
            ),
            timeout=30,
        )

    except pyodbc.Error as exc:
        print(
            "[VENDORPORTAL] Database connection failed: "
            f"{exc}"
        )
        raise

    try:
        yield connection

    except Exception:
        try:
            connection.rollback()
        except pyodbc.Error:
            pass
        raise

    finally:
        try:
            connection.close()
        except pyodbc.Error:
            pass


@contextmanager
def get_connection() -> Generator[
    pyodbc.Connection,
    None,
    None,
]:
    """Secondary Vendor Portal database connection."""

    connection: pyodbc.Connection | None = None

    try:
        connection = pyodbc.connect(
            _build_connection_string(
                server=settings.SECONDARY_DB_SERVER,
                database=settings.SECONDARY_DB_NAME,
                username=settings.SECONDARY_DB_USER,
                password=settings.SECONDARY_DB_PASSWORD,
            ),
            timeout=30,
        )

    except pyodbc.Error as exc:
        print(
            "[SECONDARY DB] Database connection failed: "
            f"{exc}"
        )
        raise

    try:
        yield connection

    except Exception:
        try:
            connection.rollback()
        except pyodbc.Error:
            pass
        raise

    finally:
        try:
            connection.close()
        except pyodbc.Error:
            pass


def rows_to_dict(
    cursor: pyodbc.Cursor,
) -> list[dict[str, Any]]:
    if not cursor.description:
        return []

    columns = [
        column[0].lower()
        for column in cursor.description
    ]

    return [
        dict(zip(columns, row))
        for row in cursor.fetchall()
    ]


def row_to_dict(
    cursor: pyodbc.Cursor,
) -> dict[str, Any] | None:
    if not cursor.description:
        return None

    row = cursor.fetchone()

    if row is None:
        return None

    columns = [
        column[0].lower()
        for column in cursor.description
    ]

    return dict(zip(columns, row))


def get_database_info(
    connection: pyodbc.Connection,
) -> dict[str, Any]:
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            SELECT
                @@SERVERNAME AS ServerName,
                DB_NAME() AS DatabaseName,
                USER_NAME() AS LoginUser
            """
        )

        row = cursor.fetchone()

        return {
            "server_name": row[0],
            "database_name": row[1],
            "login_user": row[2],
        }

    finally:
        cursor.close()



# from __future__ import annotations

# from contextlib import contextmanager
# from typing import Any, Generator

# import pyodbc

# from app.core.config import settings


# pyodbc.pooling = True


# # ============================================================
# # CONNECTION STRING
# # ============================================================

# def _build_connection_string(
#     server: str,
#     database: str,
#     username: str,
#     password: str,
#     driver: str = "ODBC Driver 17 for SQL Server",
# ) -> str:
#     """
#     Build a SQL Server pyodbc connection string.
#     """

#     return (
#         f"DRIVER={{{driver}}};"
#         f"SERVER={server};"
#         f"DATABASE={database};"
#         f"UID={username};"
#         f"PWD={password};"
#         "Encrypt=yes;"
#         "TrustServerCertificate=yes;"
#         "Connection Timeout=30;"
#     )


# # ============================================================
# # PRIMARY DATABASE
# # ============================================================

# @contextmanager
# def get_connection() -> Generator[
#     pyodbc.Connection,
#     None,
#     None,
# ]:
#     """
#     Primary Vendor Portal database connection.
#     """

#     connection: pyodbc.Connection | None = None

#     try:
#         connection = pyodbc.connect(
#             _build_connection_string(
#                 server=settings.VENDOR_DB_SERVER,
#                 database=settings.VENDOR_DB_NAME,
#                 username=settings.VENDOR_DB_USER,
#                 password=settings.VENDOR_DB_PASSWORD,
#             ),
#             timeout=30,
#         )

#     except pyodbc.Error as exc:
#         print(
#             "[VENDORPORTAL] Database connection failed: "
#             f"{exc}"
#         )
#         raise

#     try:
#         yield connection

#     except Exception:
#         try:
#             connection.rollback()
#         except pyodbc.Error:
#             pass

#         raise

#     finally:
#         try:
#             connection.close()
#         except pyodbc.Error:
#             pass


# # ============================================================
# # SECONDARY DATABASE
# # ============================================================

# @contextmanager
# def get_connection() -> Generator[
#     pyodbc.Connection,
#     None,
#     None,
# ]:
#     """
#     Secondary Vendor Portal database connection.
#     """

#     connection: pyodbc.Connection | None = None

#     try:
#         connection = pyodbc.connect(
#             _build_connection_string(
#                 server=settings.SECONDARY_DB_SERVER,
#                 database=settings.SECONDARY_DB_NAME,
#                 username=settings.SECONDARY_DB_USER,
#                 password=settings.SECONDARY_DB_PASSWORD,
#             ),
#             timeout=30,
#         )

#     except pyodbc.Error as exc:
#         print(
#             "[SECONDARY DB] Database connection failed: "
#             f"{exc}"
#         )
#         raise

#     try:
#         yield connection

#     except Exception:
#         try:
#             connection.rollback()
#         except pyodbc.Error:
#             pass

#         raise

#     finally:
#         try:
#             connection.close()
#         except pyodbc.Error:
#             pass


# # ============================================================
# # CURSOR RESULT HELPERS
# # ============================================================

# def rows_to_dict(
#     cursor: pyodbc.Cursor,
# ) -> list[dict[str, Any]]:
#     """
#     Convert all cursor rows into dictionaries with lowercase keys.
#     """

#     if not cursor.description:
#         return []

#     columns = [
#         column[0].lower()
#         for column in cursor.description
#     ]

#     return [
#         dict(
#             zip(
#                 columns,
#                 row,
#             )
#         )
#         for row in cursor.fetchall()
#     ]


# def row_to_dict(
#     cursor: pyodbc.Cursor,
# ) -> dict[str, Any] | None:
#     """
#     Convert one cursor row into a dictionary.
#     """

#     if not cursor.description:
#         return None

#     row = cursor.fetchone()

#     if row is None:
#         return None

#     columns = [
#         column[0].lower()
#         for column in cursor.description
#     ]

#     return dict(
#         zip(
#             columns,
#             row,
#         )
#     )


# # ============================================================
# # DATABASE CONNECTION INFORMATION
# # ============================================================

# def get_database_info(
#     connection: pyodbc.Connection,
# ) -> dict[str, Any]:
#     """
#     Return the connected SQL Server and database name.
#     Useful for diagnostics.
#     """

#     cursor = connection.cursor()

#     try:
#         cursor.execute(
#             """
#             SELECT
#                 @@SERVERNAME AS ServerName,
#                 DB_NAME() AS DatabaseName,
#                 USER_NAME() AS LoginUser
#             """
#         )

#         row = cursor.fetchone()

#         return {
#             "server_name": row[0],
#             "database_name": row[1],
#             "login_user": row[2],
#         }

#     finally:
#         cursor.close()


# # from __future__ import annotations

# # from contextlib import contextmanager
# # from typing import Any, Generator

# # import pyodbc

# # from app.core.config import settings
# # import re

# # pyodbc.pooling = True


# # # ============================================================
# # # CONNECTION STRING
# # # ============================================================

# # def _build_conn_str(
# #     server: str,
# #     database: str,
# #     username: str,
# #     password: str,
# # ) -> str:

# #     return (
# #         "DRIVER={ODBC Driver 17 for SQL Server};"
# #         f"SERVER={server};"
# #         f"DATABASE={database};"
# #         f"UID={username};"
# #         f"PWD={password};"
# #         "Encrypt=yes;"
# #         "TrustServerCertificate=yes;"
# #         "Connection Timeout=30;"
# #     )


# # # ============================================================
# # # PRIMARY DATABASE
# # # ============================================================

# # @contextmanager
# # def get_connection() -> Generator[
# #     pyodbc.Connection,
# #     None,
# #     None,
# # ]:
# #     conn: pyodbc.Connection | None = None

# #     try:
# #         conn = pyodbc.connect(
# #             _build_conn_str(
# #                 server=settings.VENDOR_DB_SERVER,
# #                 database=settings.VENDOR_DB_NAME,
# #                 username=settings.VENDOR_DB_USER,
# #                 password=settings.VENDOR_DB_PASSWORD,
# #             ),
# #             timeout=30,
# #         )

# #         yield conn

# #     except Exception as exc:
# #         if conn is not None:
# #             conn.rollback()

# #         print(
# #             f"[VENDORPORTAL] Connection failed: {exc}"
# #         )

# #         raise

# #     finally:
# #         if conn is not None:
# #             conn.close()


# # # ============================================================
# # # SECONDARY DATABASE
# # # ============================================================

# # @contextmanager
# # def get_connection() -> Generator[
# #     pyodbc.Connection,
# #     None,
# #     None,
# # ]:
# #     conn: pyodbc.Connection | None = None

# #     try:
# #         conn = pyodbc.connect(
# #             _build_conn_str(
# #                 server=settings.SECONDARY_DB_SERVER,
# #                 database=settings.SECONDARY_DB_NAME,
# #                 username=settings.SECONDARY_DB_USER,
# #                 password=settings.SECONDARY_DB_PASSWORD,
# #             ),
# #             timeout=30,
# #         )

# #         yield conn

# #     except Exception as exc:
# #         if conn is not None:
# #             conn.rollback()

# #         print(
# #             f"[SECONDARY DB] Connection failed: {exc}"
# #         )

# #         raise

# #     finally:
# #         if conn is not None:
# #             conn.close()


# # # ============================================================
# # # RESULT HELPERS
# # # ============================================================

# # def rows_to_dict(
# #     cursor: pyodbc.Cursor,
# # ) -> list[dict[str, Any]]:

# #     if not cursor.description:
# #         return []

# #     columns = [
# #         column[0].lower()
# #         for column in cursor.description
# #     ]

# #     return [
# #         dict(
# #             zip(
# #                 columns,
# #                 row,
# #             )
# #         )
# #         for row in cursor.fetchall()
# #     ]


# # def row_to_dict(
# #     cursor: pyodbc.Cursor,
# # ) -> dict[str, Any] | None:

# #     if not cursor.description:
# #         return None

# #     columns = [
# #         column[0].lower()
# #         for column in cursor.description
# #     ]

# #     row = cursor.fetchone()

# #     if row is None:
# #         return None

# #     return dict(
# #         zip(
# #             columns,
# #             row,
# #         )
# #     )


# # # ============================================================
# # # MULTI CURSOR
# # # ============================================================
# # class MultiCursor:
# #     """
# #     SELECT queries run only on the primary database.

# #     INSERT, UPDATE, DELETE and other write queries
# #     run on both primary and secondary databases.

# #     Fetch results always come from the primary database.
# #     """

# #     def __init__(
# #         self,
# #         primary: pyodbc.Cursor,
# #         secondary: pyodbc.Cursor,
# #     ) -> None:
# #         self._primary = primary
# #         self._secondary = secondary

# #     @staticmethod
# #     def _is_read_query(
# #         query: str,
# #     ) -> bool:

# #         # Remove leading SQL comments.
# #         cleaned_query = re.sub(
# #             r"^\s*(?:(?:--[^\n]*\n)|(?:/\*.*?\*/\s*))*",
# #             "",
# #             query,
# #             flags=re.DOTALL,
# #         ).lstrip()

# #         if not cleaned_query:
# #             return False

# #         first_keyword = cleaned_query.split(
# #             None,
# #             1,
# #         )[0].upper()

# #         return first_keyword in {
# #             "SELECT",
# #             "WITH",
# #         }

# #     def execute(
# #         self,
# #         query: str,
# #         *args: Any,
# #     ) -> "MultiCursor":

# #         # Always execute on primary.
# #         self._primary.execute(
# #             query,
# #             *args,
# #         )

# #         # SELECT queries must not run on secondary.
# #         if self._is_read_query(query):
# #             return self

# #         # Write queries execute on secondary too.
# #         self._secondary.execute(
# #             query,
# #             *args,
# #         )

# #         # Consume secondary OUTPUT results, if present.
# #         # Primary output remains available for fetchone().
# #         if self._secondary.description is not None:
# #             try:
# #                 self._secondary.fetchall()
# #             except pyodbc.Error:
# #                 pass

# #         return self

# #     def fetchone(
# #         self,
# #     ) -> Any:

# #         return self._primary.fetchone()

# #     def fetchall(
# #         self,
# #     ) -> list[Any]:

# #         return self._primary.fetchall()

# #     @property
# #     def description(
# #         self,
# #     ) -> Any:

# #         return self._primary.description

# #     @property
# #     def rowcount(
# #         self,
# #     ) -> int:

# #         return self._primary.rowcount


# # # from __future__ import annotations

# # # from contextlib import contextmanager
# # # from typing import Any, Generator

# # # import pyodbc


# # # from contextlib import contextmanager
# # # from app.core.config import settings          # ← import settings object, not variables

# # # pyodbc.pooling = True


# # # # # ── VENDORPORTAL DB (your 3 portal tables) ────────────────────
# # # # CONNECTION_STRING = (
# # # #     f"DSN={settings.SQL_DSN};"
# # # #     f"UID={settings.SQL_USERNAME};"
# # # #     f"PWD={settings.SQL_PASSWORD};"
# # # #     "TrustServerCertificate=yes;"
# # # # )
# # # # VENDOR_CONNECTION_STRING = (
# # # #     f"DSN={settings.VSQL_DSN};"
# # # #     f"UID={settings.SQL_USERNAME};"
# # # #     f"PWD={settings.SQL_PASSWORD};"
# # # #     "TrustServerCertificate=yes;"
# # # # )
# # # VENDOR_DB_CONNECTION = (
# # #     f"DRIVER={{ODBC Driver 18 for SQL Server}};"
# # #     f"SERVER={settings.VENDOR_DB_SERVER};"
# # #     f"DATABASE={settings.VENDOR_DB_NAME};"
# # #     f"UID={settings.VENDOR_DB_USER};"
# # #     f"PWD={settings.VENDOR_DB_PASSWORD};"
# # #     "TrustServerCertificate=yes;"
# # #     "Encrypt=yes;"
# # #     "Connection Timeout=30;"
# # # )
# # # # # ── D365 SQL Server (direct read + write bids) ────────────────
# # # # D365_CONNECTION_STRING = (
# # # #     f"DRIVER={{ODBC Driver 17 for SQL Server}};"
# # # #     f"SERVER={settings.D365_DB_SERVER};"
# # # #     f"DATABASE={settings.D365_DB_NAME};"
# # # #     f"UID={settings.D365_DB_USER};"
# # # #     f"PWD={settings.D365_DB_PASSWORD};"
# # # #     "TrustServerCertificate=yes;"
# # # #     "Connection Timeout=60;"
# # # # )

# # # # @contextmanager
# # # # def get_connection():
# # # #     conn = None
# # # #     try:
# # # #         conn = pyodbc.connect(VENDOR_DB_CONNECTION, timeout=10)
# # # #         yield conn
# # # #     except Exception as e:
# # # #         print(f"[VENDORPORTAL] Connection failed: {e}")  
# # # #         raise                                             
# # # #     finally:
# # # #         if conn:
# # # #             conn.close()
# # # # # @contextmanager
# # # # def get_connection():
# # # #     """VENDORPORTAL DB — vendor_portal_user, sync_log, notification_log"""
# # # #     conn = None
# # # #     try:
# # # #         conn = pyodbc.connect(VENDOR_DB_CONNECTION, timeout=10)
# # # #         yield conn
# # # #     except Exception as e:
# # # #         raise Exception(f"[VENDORPORTAL] Connection failed: {str(e)}")
# # # #     finally:
# # # #         if conn:
# # # #             conn.close()


# # # # @contextmanager
# # # # def get_connection():
# # # #     """D365 SQL Server — read RFQ/PO/vendor + write bids"""
# # # #     conn = None
# # # #     try:
# # # #         conn = pyodbc.connect(D365_CONNECTION_STRING, timeout=10)
# # # #         yield conn
# # # #     except Exception as e:
# # # #         raise Exception(f"[D365] Connection failed: {str(e)}")
# # # #     finally:
# # # #         if conn:
# # # #             conn.close()


# # # def rows_to_dict(cursor) -> list[dict]:
# # #     """Converts all cursor rows → list of dicts with lowercase keys."""
# # #     if not cursor.description:
# # #         return []
# # #     cols = [col[0].lower() for col in cursor.description]
# # #     return [dict(zip(cols, row)) for row in cursor.fetchall()]


# # # def row_to_dict(cursor) -> dict | None:
# # #     """Converts single cursor row → dict. Returns None if not found."""
# # #     if not cursor.description:
# # #         return None
# # #     cols = [col[0].lower() for col in cursor.description]
# # #     row  = cursor.fetchone()
# # #     return dict(zip(cols, row)) if row else None

# # # # app/db/base.py  — COMPLETE FILE
# # # # Adds get_connection() + MultiCursor for dual-DB writes




# # # # ── connection string builder ────────────────────────────────────────────────

# # # def _build_conn_str(
# # #     server: str,
# # #     database: str,
# # #     username: str,
# # #     password: str,
# # # ) -> str:
# # #     return (
# # #         f"DRIVER={{ODBC Driver 17 for SQL Server}};"
# # #         f"SERVER={server};"
# # #         f"DATABASE={database};"
# # #         f"UID={username};"
# # #         f"PWD={password};"
# # #         f"TrustServerCertificate=yes;"
# # #     )


# # # # # ── PRIMARY DB ───────────────────────────────────────────────────────────────

# # # @contextmanager
# # # def get_connection() -> Generator[pyodbc.Connection, None, None]:
# # #     """Primary database — existing, unchanged."""
# # #     conn = pyodbc.connect(
# # #         _build_conn_str(
# # #             server   = settings.VENDOR_DB_SERVER,
# # #             database = settings.VENDOR_DB_NAME,
# # #             username = settings.VENDOR_DB_USER,
# # #             password = settings.VENDOR_DB_PASSWORD,
# # #         )
# # #     )
# # #     try:
# # #         yield conn
# # #     except Exception:
# # #         conn.rollback()
# # #         raise
# # #     finally:
# # #         conn.close()


# # # # ── SECONDARY DB ─────────────────────────────────────────────────────────────
# # # # Same table structure, different server/database.
# # # # Add these 4 keys to your .env:
# # # #   SECONDARY_DB_SERVER
# # # #   SECONDARY_DB_NAME
# # # #   SECONDARY_DB_USER
# # # #   SECONDARY_DB_PASSWORD

# # # @contextmanager
# # # def get_connection() -> Generator[pyodbc.Connection, None, None]:
# # #     """Secondary database — same tables, different DB."""
# # #     conn = pyodbc.connect(
# # #         _build_conn_str(
# # #             server   = settings.SECONDARY_DB_SERVER,
# # #             database = settings.SECONDARY_DB_NAME,
# # #             username = settings.SECONDARY_DB_USER,
# # #             password = settings.SECONDARY_DB_PASSWORD,
# # #         )
# # #     )
# # #     try:
# # #         yield conn
# # #     except Exception:
# # #         conn.rollback()
# # #         raise
# # #     finally:
# # #         conn.close()


# # # # ── MULTI-CURSOR ──────────────────────────────────────────────────────────────
# # # # Wraps two pyodbc cursors.
# # # # Every execute() runs on BOTH databases.
# # # # Reads (fetchone, fetchall, description) come from PRIMARY only.
# # # #
# # # # Usage:
# # # #   with get_connection() as primary, get_connection() as secondary:
# # # #       cursor = MultiCursor(primary.cursor(), secondary.cursor())
# # # #       cursor.execute("INSERT ...")   ← writes to BOTH
# # # #       cursor.fetchone()              ← reads from primary only

# # # class MultiCursor:

# # #     def __init__(
# # #         self,
# # #         primary:   pyodbc.Cursor,
# # #         secondary: pyodbc.Cursor,
# # #     ) -> None:
# # #         self._primary   = primary
# # #         self._secondary = secondary

# # #     def execute(
# # #         self,
# # #         query: str,
# # #         *args: Any,
# # #     ) -> "MultiCursor":
# # #         self._primary.execute(query, *args)
# # #         self._secondary.execute(query, *args)
# # #         return self

# # #     def fetchone(self) -> Any:
# # #         return self._primary.fetchone()

# # #     def fetchall(self) -> list[Any]:
# # #         return self._primary.fetchall()

# # #     @property
# # #     def description(self) -> Any:
# # #         return self._primary.description

# # #     @property
# # #     def rowcount(self) -> int:
# # #         return self._primary.rowcount
