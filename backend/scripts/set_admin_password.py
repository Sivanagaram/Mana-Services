"""Change (or create) an admin login without deleting any data.

Usage (from the backend folder):
    venv\\Scripts\\python.exe scripts\\set_admin_password.py               -> admin + new random password
    venv\\Scripts\\python.exe scripts\\set_admin_password.py myname         -> myname + new random password
    venv\\Scripts\\python.exe scripts\\set_admin_password.py myname MyPass  -> myname + MyPass
"""
import os
import secrets
import sys
from contextlib import closing

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import get_conn, hash_password, init_db  # noqa: E402


def main() -> None:
    username = sys.argv[1] if len(sys.argv) > 1 else "admin"
    password = sys.argv[2] if len(sys.argv) > 2 else secrets.token_urlsafe(9)
    if len(password) < 8:
        sys.exit("Password must be at least 8 characters.")

    init_db()  # makes sure the tables exist; never deletes data
    with closing(get_conn()) as conn:
        if conn.execute("SELECT 1 FROM admins WHERE username = ?", (username,)).fetchone():
            conn.execute("UPDATE admins SET password_hash = ? WHERE username = ?",
                         (hash_password(password), username))
        else:
            conn.execute("INSERT INTO admins (username, password_hash) VALUES (?, ?)",
                         (username, hash_password(password)))
        # Remove other admin logins (e.g. the old default 'admin') so only this one works.
        conn.execute("DELETE FROM admins WHERE username <> ?", (username,))
        conn.commit()

    print("Admin login updated.")
    print(f"  Username: {username}")
    print(f"  Password: {password}")
    print("Keep this password safe. Run this script again any time to change it.")


if __name__ == "__main__":
    main()
