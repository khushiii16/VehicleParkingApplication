# app/models.py

from . import db
from flask_login import UserMixin
from datetime import datetime

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(10), nullable=False, default='user')

class ParkingLot(db.Model):
    __tablename__ = 'parking_lot'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    address = db.Column(db.String(200))
    pin_code = db.Column(db.String(10))
    price = db.Column(db.Float)
    max_spots = db.Column(db.Integer)

    # Back-populates link to ParkingSpot
    spots = db.relationship('ParkingSpot', back_populates='lot', lazy=True)


class ParkingSpot(db.Model):
    __tablename__ = 'parking_spot'

    id = db.Column(db.Integer, primary_key=True)
    lot_id = db.Column(db.Integer, db.ForeignKey('parking_lot.id'))
    status = db.Column(db.String(1), default='A')  # A = Available, O = Occupied

    # Relationship to ParkingLot
    lot = db.relationship('ParkingLot', back_populates='spots')

    # Let Reservation define the backref
    # Do NOT redefine the relationship to Reservation here


class Reservation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    spot_id = db.Column(db.Integer, db.ForeignKey('parking_spot.id'))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    checkin = db.Column(db.DateTime, default=datetime.utcnow)
    checkout = db.Column(db.DateTime)
    cost = db.Column(db.Float)
    vehicle_number = db.Column(db.String(20))  # ✅ Needed
    user = db.relationship('User', backref='reservations')
    # This defines the spot relationship AND makes 'reservations' accessible from ParkingSpot
    spot = db.relationship('ParkingSpot', backref='reservations')

    @property
    def lot(self):
        return self.spot.lot if self.spot else None

