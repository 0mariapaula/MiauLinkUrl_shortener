import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import test_app
from sqlalchemy.exc import IntegrityError

from miaulink.extensions import db
from miaulink.models import DailyStat, Link, User
from miaulink.services.url_service import UrlService


class ConsistencyTests(test_app.DatabaseTestCase):
    def test_failed_daily_write_rolls_back_total_increment(self):
        code = self.app.extensions['url_service'].shorten('https://example.com/rollback')
        with self.assertRaises(IntegrityError):
            self.app.extensions['url_repository'].record_access(code, None)
        self.assertEqual(db.session.scalar(db.select(Link.click_count)), 0)
        self.assertEqual(db.session.scalar(db.select(db.func.count(DailyStat.id))), 0)

    def test_concurrent_access_preserves_total_and_daily_counts(self):
        service = self.app.extensions['url_service']
        code = service.shorten('https://example.com/concurrent')
        db.session.remove()

        def visit(_):
            with self.app.app_context():
                return self.app.extensions['url_service'].register_access(code)

        with ThreadPoolExecutor(max_workers=8) as executor:
            results = list(executor.map(visit, range(40)))
        self.assertEqual(results, ['https://example.com/concurrent'] * 40)
        self.assertEqual(db.session.scalar(db.select(Link.click_count)), 40)
        stat = db.session.scalar(db.select(DailyStat))
        self.assertEqual(stat.access_count, 40)
        self.assertEqual(stat.stat_date, datetime.now(timezone.utc).date())

    def test_disabled_and_expired_never_count_and_new_requests_are_usable(self):
        service = self.app.extensions['url_service']
        code = service.shorten('https://example.com')
        link = service.get_link(code)
        link.is_active = False
        db.session.commit()
        self.assertIsNone(service.register_access(code))
        fresh = service.shorten('https://example.com')
        self.assertNotEqual(code, fresh)
        expires = datetime.now(timezone.utc) + timedelta(days=1)
        expiring = service.shorten('https://example.com', expires_at=expires)
        self.assertNotEqual(expiring, fresh)
        link = service.get_link(expiring)
        link.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.session.commit()
        self.assertIsNone(service.register_access(expiring))
        self.assertEqual(db.session.scalar(db.select(db.func.sum(Link.click_count))), 0)
        self.assertEqual(db.session.scalar(db.select(db.func.count(DailyStat.id))), 0)

    def test_reserved_codes_match_fixed_routes(self):
        for rule in self.app.url_map.iter_rules():
            if '<' not in rule.rule and rule.rule.count('/') == 1 and rule.rule != '/':
                self.assertFalse(UrlService.validate_custom_code(rule.rule[1:]), rule.rule)

    def test_search_filters_pagination_and_owner_scope(self):
        db.session.add_all([User(username='alice', password_hash='test'), User(username='bruna', password_hash='test')])
        db.session.commit()
        owners = db.session.scalars(db.select(User.id).order_by(User.id)).all()
        for i in range(13):
            db.session.add(Link(short_code=f'alice{i}', original_url=f'https://example.com/{i}', owner_id=owners[0]))
        db.session.add(Link(short_code='bruna', original_url='https://example.com/private', owner_id=owners[1]))
        db.session.commit()
        repo = self.app.extensions['url_repository']
        items, total = repo.list_for_owner(owners[0], page=2)
        self.assertEqual((len(items), total), (3, 13))
        items, total = repo.list_for_owner(owners[0], search='alice12')
        self.assertEqual(total, 1)
        items[0].is_active = False
        db.session.commit()
        self.assertEqual(repo.list_for_owner(owners[0], status='disabled')[1], 1)
        self.assertEqual(repo.list_for_owner(owners[0], status='active')[1], 12)
        items[0].expires_at = datetime.now(timezone.utc) - timedelta(days=1)
        db.session.commit()
        self.assertEqual(repo.list_for_owner(owners[0], status='expired')[1], 1)


if __name__ == '__main__':
    unittest.main()
