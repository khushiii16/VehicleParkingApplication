# app/utils.py

from .models import User
from . import db
from werkzeug.security import generate_password_hash

def create_admin():
    admin_exists = User.query.filter_by(username='admin').first()
    if not admin_exists:
        admin = User(
            username='admin',
            password=generate_password_hash('admin'),
            role='admin'
        )
        db.session.add(admin)
        db.session.commit()
