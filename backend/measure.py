# Times 10 bosses twice: scraped from the wiki, then loaded from the database.
# Run it from the backend folder:  python measure.py
from statistics import median
from time import perf_counter

from app import app, db
from models import Boss
from store import MAX_AGE, load_boss

BOSSES = [
    "yama",
    "araxxor",
    "doom of mokhaiotl",
    "vardorvis",
    "vorkath",
    "general graardor",
    "kreearra",
    "cerberus",
    "nex",
    "dagannoth rex",
]


def seconds(name):
    db.session.remove()
    start = perf_counter()
    load_boss(name)
    return perf_counter() - start


with app.app_context():
    # mark saved copies as old, so the first load has to use the wiki
    Boss.query.filter(Boss.name.in_(BOSSES)).update(
        {"scraped_at": Boss.scraped_at - 2 * MAX_AGE}
    )
    db.session.commit()

    wiki, saved = [], []
    for name in BOSSES:
        wiki.append(seconds(name))
        saved.append(seconds(name))
        print(f"{name:<20} wiki {wiki[-1]:.3f}s   database {saved[-1]:.3f}s")

    before, after = median(wiki), median(saved)
    print(f"\nMedian: {before:.3f}s from the wiki, {after:.3f}s from the database")
    print(f"Change: {(1 - after / before) * 100:.0f}% faster")
