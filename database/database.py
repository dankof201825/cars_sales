"""
Модели базы данных SQLite через SQLAlchemy
"""

from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


DEAL_STATUSES = {
    'processing': 'В процессе',
    'waiting':    'Ожидание',
    'done':       'Завершена',
    'cancelled':  'Отменена',
}

CAR_STATUSES = {
    'available': 'В наличии',
    'order':     'Под заказ',
    'sold':      'Продано',
}


class Manager(db.Model):
    __tablename__ = 'managers'

    id         = db.Column(db.Integer, primary_key=True)
    name       = db.Column(db.String(100), nullable=False)
    email      = db.Column(db.String(120), unique=True)
    phone      = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    deals = db.relationship('Deal', back_populates='manager', lazy='dynamic')

    def to_dict(self):
        return {
            'id':    self.id,
            'name':  self.name,
            'email': self.email,
            'phone': self.phone,
            'deals_count': self.deals.filter_by(status='done').count(),
        }


class Car(db.Model):
    __tablename__ = 'cars'

    id           = db.Column(db.Integer, primary_key=True)
    brand        = db.Column(db.String(60), nullable=False)
    model        = db.Column(db.String(80), nullable=False)
    year         = db.Column(db.Integer, nullable=False)
    color        = db.Column(db.String(40))
    fuel         = db.Column(db.String(20), default='Бензин')
    transmission = db.Column(db.String(10), default='AT')
    engine       = db.Column(db.String(20))
    mileage      = db.Column(db.Integer, default=0)
    price        = db.Column(db.BigInteger, nullable=False)
    vin          = db.Column(db.String(17), unique=True, nullable=True)
    status       = db.Column(db.String(20), default='available')  # available | order | sold
    created_at   = db.Column(db.DateTime, default=datetime.utcnow)
    image_path = db.Column(db.String(255), nullable=True, default='/static/img/default-car.png')

    deals = db.relationship('Deal', back_populates='car', lazy='dynamic')

    def to_dict(self):
        return {
            'id':           self.id,
            'brand':        self.brand,
            'model':        self.model,
            'year':         self.year,
            'color':        self.color,
            'fuel':         self.fuel,
            'transmission': self.transmission,
            'engine':       self.engine,
            'mileage':      self.mileage,
            'price':        self.price,
            'vin':          self.vin,
            'status':       self.status,
            'status_label': CAR_STATUSES.get(self.status, self.status),
            'created_at':   self.created_at.strftime('%d.%m.%Y'),
            'image_url': self.image_path or '/static/img/default-car.png',
        }


class Client(db.Model):
    __tablename__ = 'clients'

    id         = db.Column(db.Integer, primary_key=True)
    name       = db.Column(db.String(120), nullable=False)
    phone      = db.Column(db.String(20))
    email      = db.Column(db.String(120))
    vip        = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    deals = db.relationship('Deal', back_populates='client', lazy='dynamic')

    @property
    def initials(self):
        parts = self.name.split()
        return ''.join(p[0] for p in parts[:2]).upper()

    @property
    def total_spent(self):
        return sum(d.price for d in self.deals.filter_by(status='done'))

    @property
    def client_status(self):
        count = self.deals.filter_by(status='done').count()
        if self.vip or count >= 3:
            return 'vip'
        elif count >= 1:
            return 'active'
        return 'new'

    def to_dict(self):
        last = self.deals.order_by(Deal.created_at.desc()).first()
        return {
            'id':          self.id,
            'name':        self.name,
            'initials':    self.initials,
            'phone':       self.phone,
            'email':       self.email,
            'vip':         self.vip,
            'deals_count': self.deals.count(),
            'total_spent': self.total_spent,
            'status':      self.client_status,
            'last_deal':   last.created_at.strftime('%d.%m.%Y') if last else '—',
            'created_at':  self.created_at.strftime('%d.%m.%Y'),
        }


class Deal(db.Model):
    __tablename__ = 'deals'

    id         = db.Column(db.Integer, primary_key=True)
    car_id     = db.Column(db.Integer, db.ForeignKey('cars.id'), nullable=False)
    client_id  = db.Column(db.Integer, db.ForeignKey('clients.id'), nullable=False)
    manager_id = db.Column(db.Integer, db.ForeignKey('managers.id'), nullable=False)
    price      = db.Column(db.BigInteger, nullable=False)
    status     = db.Column(db.String(20), default='processing')  # processing | waiting | done | cancelled
    comment    = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    car     = db.relationship('Car',     back_populates='deals')
    client  = db.relationship('Client',  back_populates='deals')
    manager = db.relationship('Manager', back_populates='deals')

    def to_dict(self):
        return {
            'id':           self.id,
            'car_id':       self.car_id,
            'car':          f"{self.car.brand} {self.car.model}",
            'car_year':     self.car.year,
            'car_engine':   self.car.engine,
            'car_trans':    self.car.transmission,
            'vin':          self.car.vin,
            'client_id':    self.client_id,
            'client':       self.client.name,
            'manager_id':   self.manager_id,
            'manager':      self.manager.name,
            'price':        self.price,
            'status':       self.status,
            'status_label': DEAL_STATUSES.get(self.status, self.status),
            'comment':      self.comment,
            'created_at':   self.created_at.strftime('%d.%m.%Y'),
            'car_image': self.car.image_path or '/static/img/default-car.png',
        }


class Activity(db.Model):
    __tablename__ = 'activity'

    id         = db.Column(db.Integer, primary_key=True)
    text       = db.Column(db.String(255), nullable=False)
    category   = db.Column(db.String(30))   # deal | car | client
    status     = db.Column(db.String(30))   # done | processing | waiting | cancelled | new | available
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id':         self.id,
            'text':       self.text,
            'category':   self.category,
            'status':     self.status,
            'created_at': self.created_at.strftime('%d.%m.%Y %H:%M'),
        }
