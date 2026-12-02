"""Add three sample blog posts. Run with: python -m db.seed"""
from sqlmodel import Session, select

from db.db import engine
from db.schemas.blog_schemas import BlogPost
import db.schemas.user_schemas  # noqa: F401  (loads User, which BlogPost's relationships refer to)

LOREM = ("Lorem ipsum dolor sit amet, consectetur adipiscing elit, sed do eiusmod tempor incididunt ut "
         "labore et dolore magna aliqua. Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris "
         "nisi ut aliquip ex ea commodo consequat. Duis aute irure dolor in reprehenderit in voluptate velit "
         "esse cillum dolore eu fugiat nulla pariatur. Excepteur sint occaecat cupidatat non proident, sunt "
         "in culpa qui officia deserunt mollit anim id est laborum.")

SAMPLES = [
    ("Lorem ipsum", "Lorem ipsum dolor sit amet, consectetur adipiscing elit."),
    ("Ut enim ad minim", "Ut enim ad minim veniam, quis nostrud exercitation."),
    ("Duis aute irure", "Duis aute irure dolor in reprehenderit in voluptate."),
]

def seed():
    with Session(engine) as session:
        if session.exec(select(BlogPost)).first():
            print("Database already has blog posts, nothing to do.")
            return
        for title, teaser in SAMPLES:
            session.add(BlogPost(title=title, teaser=teaser, content=LOREM,
                                 cover_image="/static/img/post-bg.jpg", published=True))
        session.commit()
        print(f"Added {len(SAMPLES)} blog posts.")

if __name__ == "__main__":
    seed()
