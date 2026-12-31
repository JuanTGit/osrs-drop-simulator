import random
from flask import jsonify, request
from app import app, db
from models import Boss, GameSession
from store import load_boss


@app.errorhandler(LookupError)
def not_found(error):
    return jsonify({'error': error.args[0]}), 404


def find_session(session_id):
    # the lock makes a second click wait, so two rolls can't overwrite each other
    game = db.session.get(GameSession, session_id, with_for_update=True)
    if game is None:
        raise LookupError('No session with that id')
    return game


@app.get('/bosses')
def list_bosses():
    bosses = Boss.query.order_by(Boss.name).all()
    return jsonify([{'name': b.name, 'image': b.image} for b in bosses])


@app.get('/bosses/<name>')
def get_boss(name):
    boss = load_boss(name)
    return jsonify({
        'name': boss.name,
        'image': boss.image,
        'scraped_at': boss.scraped_at.isoformat(),
        'drops': [
            {'name': d.name, 'quantity': d.quantity, 'value': d.value, 'rarity': d.rarity, 'image': d.image}
            for d in boss.drops
        ],
    })


@app.post('/sessions')
def start_session():
    name = (request.get_json(silent=True) or {}).get('boss', '').strip()
    if not name:
        return jsonify({'error': 'No boss name provided'}), 400
    game = GameSession(boss=load_boss(name))
    db.session.add(game)
    db.session.commit()
    return jsonify(game.to_dict()), 201


@app.post('/sessions/<session_id>/rolls')
def roll_drop(session_id):
    game = find_session(session_id)
    drops = game.boss.drops
    drop = random.choices(drops, weights=[d.chance for d in drops])[0]
    game.add_drop(drop)
    db.session.commit()
    return jsonify(game.to_dict()), 201


@app.delete('/sessions/<session_id>/rolls/last')
def undo_roll(session_id):
    game = find_session(session_id)
    game.undo_last()
    db.session.commit()
    return jsonify(game.to_dict())


@app.delete('/sessions/<session_id>/items')
def clear_items(session_id):
    game = find_session(session_id)
    game.clear()
    db.session.commit()
    return jsonify(game.to_dict())
