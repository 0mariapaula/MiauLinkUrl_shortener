from datetime import datetime

from sqlalchemy import update

from ..extensions import db
from ..models import Link, utc_now


class SqlLinkRepository:
    """Persistence operations for Link records using SQLAlchemy."""

    def find_by_code(self, short_code):
        return db.session.scalar(db.select(Link).where(Link.short_code == short_code))

    def find_by_url(self, original_url):
        return db.session.scalar(db.select(Link).where(Link.original_url == original_url))

    def add(self, short_code, original_url, click_count=0, created_at=None, updated_at=None):
        link = Link(
            short_code=short_code,
            original_url=original_url,
            click_count=click_count,
            created_at=created_at,
            updated_at=updated_at,
        )
        db.session.add(link)
        db.session.flush()
        return link

    def list_recent(self, limit=5):
        statement = db.select(Link).order_by(Link.id.desc()).limit(limit)
        return list(reversed(db.session.scalars(statement).all()))

    def list_all(self):
        return db.session.scalars(db.select(Link).order_by(Link.id)).all()

    def increment_click_count(self, short_code):
        statement = (
            update(Link)
            .where(Link.short_code == short_code)
            .values(click_count=Link.click_count + 1, updated_at=utc_now())
        )
        result = db.session.execute(statement)
        return result.rowcount == 1

    def commit(self):
        db.session.commit()

    def rollback(self):
        db.session.rollback()
