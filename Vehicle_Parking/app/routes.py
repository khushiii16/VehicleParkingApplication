from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from .models import User, ParkingLot, ParkingSpot, Reservation
from . import db, login_manager
from datetime import datetime

bp = Blueprint('main', __name__)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Home Page
@bp.route('/')
def home():
    return render_template('index.html')

# Registration
@bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        hashed_pw = generate_password_hash(password)
        user = User(username=username, password=hashed_pw, role='user')
        db.session.add(user)
        db.session.commit()
        return redirect(url_for('main.login'))
    return render_template('register.html')

# Login
@bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('main.dashboard'))
        else:
            flash('Invalid credentials')
    return render_template('login.html')

# Dashboard
@bp.route('/dashboard')
@login_required
def dashboard():
    lots = ParkingLot.query.all()
    if current_user.role == 'admin':
        lot_data = []
        for lot in lots:
            total_spots = len(lot.spots)
            occupied_spots = sum(1 for spot in lot.spots if spot.status == 'O')
            available_spots = total_spots - occupied_spots

            # Get all reservations (even if released) for this lot, join with user
            reservations = (
                Reservation.query
                .join(ParkingSpot)
                .join(User)
                .filter(ParkingSpot.lot_id == lot.id, Reservation.checkout == None)
                .all()
            )

            lot_data.append({
                'lot': lot,
                'total_spots': total_spots,
                'available_spots': available_spots,
                'reservations': reservations
            })

        return render_template('admin_dashboard.html', lot_data=lot_data)
    else:
        user_reservation = Reservation.query.filter_by(user_id=current_user.id, checkout=None).first()
        history = Reservation.query.filter_by(user_id=current_user.id).order_by(Reservation.checkin.desc()).all()
        return render_template('user_dashboard.html', lots=lots, reservation=user_reservation, history=history)


# Logout
@bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.')
    return redirect(url_for('main.login'))

# Add Lot (Admin only)
@bp.route('/add_lot', methods=['POST'])
@login_required
def add_lot():
    if current_user.role != 'admin':
        return redirect(url_for('main.dashboard'))

    name = request.form['name']
    address = request.form['address']
    pin_code = request.form['pin_code']
    price = float(request.form['price'])
    max_spots = int(request.form['max_spots'])

    lot = ParkingLot(name=name, address=address, pin_code=pin_code, price=price, max_spots=max_spots)
    db.session.add(lot)
    db.session.commit()

    # Create empty spots
    for _ in range(max_spots):
        spot = ParkingSpot(lot_id=lot.id)
        db.session.add(spot)
    db.session.commit()

    flash('Parking lot added.')
    return redirect(url_for('main.dashboard'))

# Add Spot to Lot (Admin only)
@bp.route('/add_spot/<int:lot_id>', methods=['POST'])
@login_required
def add_spot(lot_id):
    if current_user.role != 'admin':
        return redirect(url_for('main.dashboard'))

    lot = ParkingLot.query.get_or_404(lot_id)
    new_spot = ParkingSpot(lot_id=lot.id)
    lot.max_spots += 1
    db.session.add(new_spot)
    db.session.commit()

    flash('New spot added.')
    return redirect(url_for('main.dashboard'))

# Delete Lot (Admin only)
@bp.route('/delete_lot/<int:lot_id>', methods=['POST'])
@login_required
def delete_lot(lot_id):
    if current_user.role != 'admin':
        return redirect(url_for('main.dashboard'))

    lot = ParkingLot.query.get_or_404(lot_id)
    db.session.delete(lot)
    db.session.commit()
    flash('Lot deleted.')
    return redirect(url_for('main.dashboard'))

# Reserve Spot
@bp.route('/reserve/<int:lot_id>', methods=['GET', 'POST'])
@login_required
def reserve(lot_id):
    lot = ParkingLot.query.get_or_404(lot_id)

    if request.method == 'POST':
        vehicle_number = request.form['vehicle_number']

        # Check if user already has an active reservation
        existing = Reservation.query.filter_by(user_id=current_user.id, checkout=None).first()
        if existing:
            flash('You already have an active reservation.')
            return redirect(url_for('main.dashboard'))

        # Get available spot
        spot = ParkingSpot.query.filter_by(lot_id=lot.id, status='A').first()
        if not spot:
            flash('No available spots in this lot.')
            return redirect(url_for('main.dashboard'))

        spot.status = 'O'
        reservation = Reservation(
            spot_id=spot.id,
            user_id=current_user.id,
            checkin=datetime.utcnow(),
            cost=lot.price,
            vehicle_number=vehicle_number
        )
        db.session.add(reservation)
        db.session.commit()
        flash(f'Spot {spot.id} reserved successfully.')
        return redirect(url_for('main.dashboard'))

    return render_template('reserve.html', lot=lot)

# Release Spot
@bp.route('/release')
@login_required
def release():
    reservation = Reservation.query.filter_by(user_id=current_user.id, checkout=None).first()
    if reservation:
        reservation.checkout = datetime.utcnow()
        reservation.spot.status = 'A'
        db.session.commit()
        flash('Spot released.')
    else:
        flash('No active reservation.')
    return redirect(url_for('main.dashboard'))

# View Reservation History
@bp.route('/history')
@login_required
def history():
    reservations = Reservation.query.filter_by(user_id=current_user.id).order_by(Reservation.checkin.desc()).all()
    return render_template('history.html', reservations=reservations)

# Admin View - All Reservations
@bp.route('/all_reservations')
@login_required
def all_reservations():
    if current_user.role != 'admin':
        return redirect(url_for('main.dashboard'))

    reservations = Reservation.query.order_by(Reservation.checkin.desc()).all()
    return render_template('all_reservations.html', reservations=reservations)

