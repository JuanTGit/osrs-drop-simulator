from datetime import datetime, timedelta, timezone
from sqlalchemy.exc import IntegrityError
from app import db
from models import Boss, Drop
from scraper import scrape_boss

MAX_AGE = timedelta(days=1)  # prices change, so refresh daily


def load_boss(name):
    name = name.replace('_', ' ').strip().lower()
    now = datetime.now(timezone.utc)

    boss = Boss.query.filter_by(name=name).first()
    if boss and now - boss.scraped_at < MAX_AGE:
        return boss  # saved copy, no wiki request

    image, drops = scrape_boss(name)
    boss = boss or Boss(name=name)
    boss.image, boss.scraped_at = image, now
    boss.drops = [Drop(**d) for d in drops]
    db.session.add(boss)
    try:
        db.session.commit()
    except IntegrityError:  # another visitor saved this boss a moment earlier
        db.session.rollback()
        boss = Boss.query.filter_by(name=name).first()
    return boss
