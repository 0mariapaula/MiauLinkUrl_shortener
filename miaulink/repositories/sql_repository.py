from datetime import date, datetime, timezone

from sqlalchemy import func, or_, select, update

from ..extensions import db
from ..models import DailyStat, Link, User, utc_now


class SqlLinkRepository:
    """Persistence operations for links, users and aggregated daily stats."""

    def find_by_code(self, short_code):
        return db.session.scalar(select(Link).where(Link.short_code == short_code))

    def find_by_url(self, original_url, owner_id=None):
        statement = select(Link).where(Link.original_url == original_url)
        if owner_id is None:
            statement = statement.where(Link.owner_id.is_(None))
        else:
            statement = statement.where(Link.owner_id == owner_id)
        return db.session.scalar(statement)

    def add(
        self,
        short_code,
        original_url,
        click_count=0,
        created_at=None,
        updated_at=None,
        owner_id=None,
        expires_at=None,
    ):
        link = Link(
            short_code=short_code,
            original_url=original_url,
            click_count=click_count,
            created_at=created_at,
            updated_at=updated_at,
            owner_id=owner_id,
            expires_at=expires_at,
        )
        db.session.add(link)
        db.session.flush()
        return link

    def list_recent(self, limit=5):
        statement = select(Link).order_by(Link.id.desc()).limit(limit)
        return list(reversed(db.session.scalars(statement).all()))

    def list_all(self):
        return db.session.scalars(select(Link).order_by(Link.id)).all()

    def list_for_owner(self, owner_id, search=None, status=None, page=1, per_page=10):
        statement = select(Link).where(Link.owner_id == owner_id).order_by(Link.id.desc())
        if search:
            term = f"%{search}%"
            statement = statement.where(
                or_(Link.short_code.ilike(term), Link.original_url.ilike(term))
            )
        now = datetime.now(timezone.utc)
        if status == "active":
            statement = statement.where(Link.is_active.is_(True)).where(
                or_(Link.expires_at.is_(None), Link.expires_at > now)
            )
        elif status == "expired":
            statement = statement.where(Link.expires_at <= now)
        elif status == "disabled":
            statement = statement.where(Link.is_active.is_(False))
        total = db.session.scalar(select(func.count()).select_from(statement.subquery())) or 0
        items = db.session.scalars(statement.offset((page - 1) * per_page).limit(per_page)).all()
        return items, total

    def find_owned(self, link_id, owner_id):
        return db.session.scalar(
            select(Link).where(Link.id == link_id, Link.owner_id == owner_id)
        )

    def increment_click_count(self, short_code):
        statement = (
            update(Link)
            .where(Link.short_code == short_code)
            .values(click_count=Link.click_count + 1, updated_at=utc_now())
        )
        result = db.session.execute(statement)
        return result.rowcount == 1

    def record_access(self, short_code, today: date):
        now = datetime.now(timezone.utc)
        # A prior read may have opened a read transaction in the scoped session.
        # End it before starting the atomic write transaction.
        db.session.rollback()
        with db.session.begin():
            # The conditional write locks/serializes this link before touching its
            # daily counter. SQL increments avoid lost updates between workers.
            link = db.session.execute(
                update(Link).where(
                    Link.short_code == short_code,
                    Link.is_active.is_(True),
                    or_(Link.expires_at.is_(None), Link.expires_at > now),
                ).values(click_count=Link.click_count + 1, updated_at=now)
                .returning(Link.id, Link.original_url)
            ).first()
            if link is None:
                return None
            result = db.session.execute(
                update(DailyStat).where(
                    DailyStat.link_id == link.id, DailyStat.stat_date == today
                ).values(access_count=DailyStat.access_count + 1)
            )
            if result.rowcount == 0:
                db.session.add(DailyStat(link_id=link.id, stat_date=today, access_count=1))
            return link.original_url

    def stats_for_owner(self, owner_id):
        links = db.session.scalars(select(Link).where(Link.owner_id == owner_id)).all()
        link_ids = [link.id for link in links]
        daily = []
        if link_ids:
            daily = db.session.execute(
                select(DailyStat.stat_date, func.sum(DailyStat.access_count))
                .where(DailyStat.link_id.in_(link_ids))
                .group_by(DailyStat.stat_date)
                .order_by(DailyStat.stat_date)
            ).all()
        return links, daily

    def commit(self):
        db.session.commit()

    def rollback(self):
        db.session.rollback()


class UserRepository:
    def find_by_username(self, username):
        return db.session.scalar(select(User).where(User.username == username))

    def add(self, username, password_hash):
        user = User(username=username, password_hash=password_hash)
        db.session.add(user)
        db.session.flush()
        return user
