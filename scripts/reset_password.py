"""
Sets a new password for an account, for whoever runs the server.

    python run.py reset-password someone@example.com
"""
import asyncio
import getpass
import sys

from app.auth.service import hash_password
from app.database import db


async def main(email: str) -> int:
    password = getpass.getpass("New password (at least 10 characters): ")
    if len(password) < 10:
        print("Too short.")
        return 1
    try:
        user = await db["users"].find_one_and_update(
            {"email": email.strip().lower()}, {"$set": {"password": await hash_password(password)}}
        )
        if user is None:
            print("There is no account with this email.")
            return 1
        await db["sessions"].delete_many({"user_id": str(user["_id"])})
        print("Password changed.")
        return 0
    finally:
        await db.close()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python run.py reset-password EMAIL")
    raise SystemExit(asyncio.run(main(sys.argv[1])))
