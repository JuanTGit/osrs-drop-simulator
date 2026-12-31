from uuid import uuid4
from app import db


class Boss(db.Model):
    __tablename__ = 'bosses'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False)
    image = db.Column(db.Text)
    scraped_at = db.Column(db.DateTime(timezone=True), nullable=False)
    drops = db.relationship('Drop', cascade='all, delete-orphan', lazy='selectin')


class Drop(db.Model):
    __tablename__ = 'drops'

    id = db.Column(db.Integer, primary_key=True)
    boss_id = db.Column(db.ForeignKey('bosses.id'), nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    value = db.Column(db.BigInteger, nullable=False)  # some items pass 2.1 billion gp
    chance = db.Column(db.Float, nullable=False)      # 1/381 is saved as 0.0026
    rarity = db.Column(db.String(40), nullable=False)  # the text people see, like 1/381
    image = db.Column(db.Text)


# One visitor's run at one boss. This replaces the shared Player in player.py.
class GameSession(db.Model):
    __tablename__ = 'game_sessions'

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid4()))
    boss_id = db.Column(db.ForeignKey('bosses.id'), nullable=False)
    kills = db.Column(db.Integer, nullable=False, default=0)
    inventory = db.Column(db.JSON, nullable=False, default=dict)
    last_drop = db.Column(db.JSON)
    boss = db.relationship('Boss')

    def add_drop(self, drop):
        items = dict(self.inventory)  # a new dict, so SQLAlchemy notices the change
        owned = items.get(drop.name, {'quantity': 0, 'value': 0})
        items[drop.name] = {
            'quantity': owned['quantity'] + drop.quantity,
            'value': owned['value'] + drop.value,
            'image': drop.image,
        }
        self.inventory = items
        self.kills += 1
        self.last_drop = {
            'name': drop.name,
            'quantity': drop.quantity,
            'value': drop.value,
            'rarity': drop.rarity,
            'image': drop.image,
        }

    def undo_last(self):
        if not self.last_drop:
            return
        items = dict(self.inventory)
        last = self.last_drop
        owned = items.pop(last['name'])
        if owned['quantity'] > last['quantity']:
            items[last['name']] = {
                'quantity': owned['quantity'] - last['quantity'],
                'value': owned['value'] - last['value'],
                'image': owned['image'],
            }
        self.inventory = items
        self.last_drop = None

    def clear(self):
        self.inventory = {}
        self.last_drop = None
        self.kills = 0

    def to_dict(self):
        return {
            'id': self.id,
            'boss': self.boss.name,
            'image': self.boss.image,
            'kills': self.kills,
            'total': sum(item['value'] for item in self.inventory.values()),
            'inventory': self.inventory,
            'drop': self.last_drop,
        }
