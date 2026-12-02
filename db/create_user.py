"""Create a user from the command line, for example the first author or admin.

    python -m db.create_user jsmith@email.com John Smith --author --superuser
"""
import argparse
import getpass

from sqlmodel import Session, select

from api.auth_apis import get_password_hash_api
from db.db import engine
from db.schemas.user_schemas import User

def main():
    parser = argparse.ArgumentParser(description="Create a user.")
    parser.add_argument("email")
    parser.add_argument("first_name")
    parser.add_argument("last_name")
    parser.add_argument("--author", action="store_true", help="can create and edit blog posts")
    parser.add_argument("--superuser", action="store_true", help="can use the site admin pages")
    args = parser.parse_args()

    password = getpass.getpass("Password: ")
    if len(password) < 8 or password != getpass.getpass("Password (again): "):
        raise SystemExit("Passwords must match and be at least 8 characters.")

    with Session(engine) as session:
        if session.exec(select(User).where(User.email == args.email)).first():
            raise SystemExit(f"A user with the email {args.email} already exists.")
        session.add(User(first_name=args.first_name, last_name=args.last_name,
                         email=args.email, username=args.email,
                         profile_image="/static/img/default_profile.png",
                         is_author=args.author, is_superuser=args.superuser,
                         hashed_password=get_password_hash_api(password)))
        session.commit()
    print(f"Created {args.email}.")

if __name__ == "__main__":
    main()
