"""Run once to make yourself the admin: python create_admin.py"""
import sys
from getpass import getpass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "backend"))
from app.users import make_admin  # noqa: E402

try:
    make_admin(input("Your email: "), input("Your name: "), getpass("Password (10+ characters): "))
    print("Admin account ready. Sign in from the app.")
except ValueError as exc:
    sys.exit(str(exc))
