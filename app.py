from flask import Flask, render_template, redirect, url_for, flash, request
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_bcrypt import Bcrypt
from datetime import datetime, timedelta
from whitenoise import WhiteNoise

import os

app = Flask(__name__)

# ── Serve static files in production (Gunicorn/Render) via WhiteNoise ──
app.wsgi_app = WhiteNoise(app.wsgi_app, root='static/', prefix='static')
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-prod') 
# MySQL Configuration - Update 'password' if needed
# app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:password@localhost/farm_market_db'

# Database Configuration for Render (PostgreSQL) or Local (SQLite)
database_url = os.environ.get('DATABASE_URL', 'sqlite:///site.db')
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)

app.config['SQLALCHEMY_DATABASE_URI'] = database_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'index'

# --- Models ---
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(150), nullable=False)
    role = db.Column(db.String(50), nullable=False) # 'farmer' or 'vendor'
    phone = db.Column(db.String(20), nullable=True)
    location = db.Column(db.String(100), nullable=True)
    listings = db.relationship('CropListing', backref='farmer', lazy=True)
    demands = db.relationship('MarketDemand', backref='vendor', lazy=True)
    agri_inputs = db.relationship('AgriInput', backref='vendor', lazy=True)
    transports = db.relationship('TransportService', backref='owner', lazy=True)
    warehouses = db.relationship('WarehouseService', backref='owner', lazy=True)

    def set_password(self, password):
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')

    def check_password(self, password):
        return bcrypt.check_password_hash(self.password_hash, password)

class CropListing(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    farmer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    crop_name = db.Column(db.String(100), nullable=False)
    quantity_kg = db.Column(db.Float, nullable=False)
    price_per_kg = db.Column(db.Float, nullable=False)
    harvest_date = db.Column(db.String(20), nullable=False) # YYYY-MM-DD
    status = db.Column(db.String(20), default='Available')

class MarketDemand(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    vendor_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    crop_name = db.Column(db.String(100), nullable=False)
    quantity_kg = db.Column(db.Float, nullable=False)
    max_price_per_kg = db.Column(db.Float, nullable=False)
    date_needed_by = db.Column(db.String(20), nullable=False) # YYYY-MM-DD
    status = db.Column(db.String(20), default='Open')

class AgriInput(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    vendor_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    product_name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False) # Fertilizer, Pesticide, Seeds, etc.
    quantity_available = db.Column(db.Float, nullable=False)
    price = db.Column(db.Float, nullable=False)
    expiry_date = db.Column(db.String(20), nullable=False) # e.g. "2024-12-31" - host period
    location_hub = db.Column(db.String(100), nullable=False) # e.g. Panchayat Office
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='Available')

class TransportService(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False) # Who posted this
    provider_name = db.Column(db.String(100), nullable=False)
    vehicle_type = db.Column(db.String(50), nullable=False) # Truck, Van, Tractor
    capacity_tonnes = db.Column(db.Float, nullable=False)
    price_per_km = db.Column(db.Float, nullable=False)
    contact_number = db.Column(db.String(20), nullable=False)
    location_base = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(20), default='Available')

class WarehouseService(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False) # Who posted this
    owner_name = db.Column(db.String(100), nullable=False)
    location = db.Column(db.String(100), nullable=False)
    capacity_sqft = db.Column(db.Float, nullable=False)
    storage_type = db.Column(db.String(50), nullable=False) # Cold Storage, Dry, Silo
    price_per_day = db.Column(db.Float, nullable=False)
    contact_number = db.Column(db.String(20), nullable=False)
    status = db.Column(db.String(20), default='Available')

class Subsidy(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    scheme_name = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(100), nullable=False) # Seeds, Machinery, Loan, Insurance
    eligibility = db.Column(db.Text, nullable=False)
    benefit_amount = db.Column(db.String(100), nullable=False) # e.g. "Rs. 6000/year" or "50% Subsidy"
    govt_link = db.Column(db.String(300), nullable=False)

class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    description = db.Column(db.String(200), nullable=False)
    status = db.Column(db.String(50), default='Success')
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- Routes ---

@app.route('/')
def index():
    if current_user.is_authenticated:
        if current_user.role == 'farmer':
            return redirect(url_for('farmer_dashboard'))
        elif current_user.role == 'vendor':
            return redirect(url_for('vendor_dashboard'))
    return render_template('index.html')

@app.route('/login/farmer', methods=['GET', 'POST'])
def farmer_login():
    if current_user.is_authenticated:
         if current_user.role == 'farmer':
            return redirect(url_for('farmer_dashboard'))
         return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username, role='farmer').first()
        
        if user and user.check_password(password):
            login_user(user)
            flash('Login successful!', 'success')
            return redirect(url_for('farmer_dashboard'))
        else:
            flash('Invalid username or password for Farmer login.', 'error')
            
    return render_template('farmer_login.html')

@app.route('/login/vendor', methods=['GET', 'POST'])
def vendor_login():
    if current_user.is_authenticated:
        if current_user.role == 'vendor':
            return redirect(url_for('vendor_dashboard'))
        return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username, role='vendor').first()

        if user and user.check_password(password):
            login_user(user)
            flash('Login successful!', 'success')
            return redirect(url_for('vendor_dashboard'))
        else:
            flash('Invalid username or password for Vendor login.', 'error')

    return render_template('vendor_login.html')

@app.route('/register', methods=['GET', 'POST']) # Demo Redirect
def register():
    return redirect(url_for('index'))

@app.route('/register/farmer', methods=['GET', 'POST'])
def register_farmer():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        phone = request.form.get('phone')
        location = request.form.get('location')
        
        if password != confirm_password:
            flash('Passwords do not match!', 'error')
            return redirect(url_for('register_farmer'))
            
        if User.query.filter_by(username=username).first():
            flash('Username already exists.', 'error')
            return redirect(url_for('register_farmer'))
            
        new_user = User(username=username, role='farmer', phone=phone, location=location)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()
        
        flash('Account created! Please login.', 'success')
        return redirect(url_for('farmer_login'))
        
    return render_template('farmer_register.html')

@app.route('/register/vendor', methods=['GET', 'POST'])
def register_vendor():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        phone = request.form.get('phone')
        location = request.form.get('location')
        
        if password != confirm_password:
            flash('Passwords do not match!', 'error')
            return redirect(url_for('register_vendor'))
            
        if User.query.filter_by(username=username).first():
            flash('Username already exists.', 'error')
            return redirect(url_for('register_vendor'))
            
        new_user = User(username=username, role='vendor', phone=phone, location=location)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()
        
        flash('Account created! Please login.', 'success')
        return redirect(url_for('vendor_login'))
        
    return render_template('vendor_register.html')

# --- Marketplace Routes ---

@app.route('/dashboard/farmer', methods=['GET', 'POST'])
@login_required
def farmer_dashboard():
    if current_user.role != 'farmer':
        flash('Access denied.', 'error')
        return redirect(url_for('index'))
    
    # Handle listing creation
    if request.method == 'POST':
        crop = request.form.get('crop_name')
        qty = request.form.get('quantity_kg')
        price = request.form.get('price_per_kg')
        harvest = request.form.get('harvest_date')
        
        if crop and qty and price:
            listing = CropListing(
                farmer_id=current_user.id,
                crop_name=crop,
                quantity_kg=float(qty),
                price_per_kg=float(price),
                harvest_date=harvest
            )
            db.session.add(listing)
            db.session.commit()
            flash('Crop listed successfully!', 'success')
            return redirect(url_for('farmer_dashboard'))

    # Get Market Demands (what vendors want)
    market_demands = MarketDemand.query.order_by(MarketDemand.id.desc()).all()
    
    # Get Agri Inputs (what vendors are selling) - Available for farmers to buy
    agri_inputs = AgriInput.query.order_by(AgriInput.id.desc()).all()
    
    return render_template('farmer_dashboard.html', user=current_user, market_demands=market_demands, agri_inputs=agri_inputs)

@app.route('/listing/delete/<int:id>')
@login_required
def delete_listing(id):
    listing = CropListing.query.get_or_404(id)
    if listing.farmer_id != current_user.id:
        flash('Unauthorized action.', 'error')
        return redirect(url_for('farmer_dashboard'))
    
    db.session.delete(listing)
    db.session.commit()
    flash('Listing removed.', 'info')
    return redirect(url_for('farmer_dashboard'))

@app.route('/dashboard/vendor', methods=['GET', 'POST'])
@login_required
def vendor_dashboard():
    if current_user.role != 'vendor':
        flash('Access denied.', 'error')
        return redirect(url_for('index'))
    
    # Handle demand creation
    if request.method == 'POST':
        crop = request.form.get('crop_name')
        qty = request.form.get('quantity_kg')
        price = request.form.get('max_price_per_kg')
        date_needed = request.form.get('date_needed_by')
        
        if crop and qty and price:
            demand = MarketDemand(
                vendor_id=current_user.id,
                crop_name=crop,
                quantity_kg=float(qty),
                max_price_per_kg=float(price),
                date_needed_by=date_needed
            )
            db.session.add(demand)
            db.session.commit()
            flash('Demand posted successfully!', 'success')
            return redirect(url_for('vendor_dashboard'))
        
    # Handle Agri Input creation (Selling to farmers)
    if request.method == 'POST' and 'product_name' in request.form:
        product = request.form.get('product_name')
        category = request.form.get('category')
        qty = request.form.get('quantity')
        price = request.form.get('price')
        expiry = request.form.get('expiry_date')
        location = request.form.get('location_hub')
        desc = request.form.get('description')

        if product and qty and price:
            new_input = AgriInput(
                vendor_id=current_user.id,
                product_name=product,
                category=category,
                quantity_available=float(qty),
                price=float(price),
                expiry_date=expiry,
                location_hub=location,
                description=desc
            )
            db.session.add(new_input)
            db.session.commit()
            flash('Agri-Input listed successfully!', 'success')
            return redirect(url_for('vendor_dashboard'))

    # Get all listings (Supply from farmers)
    listings = CropListing.query.order_by(CropListing.id.desc()).all()
    
    # Get my posted inputs
    my_inputs = AgriInput.query.filter_by(vendor_id=current_user.id).order_by(AgriInput.id.desc()).all()
    
    return render_template('vendor_dashboard.html', user=current_user, listings=listings, my_inputs=my_inputs)

@app.route('/demand/delete/<int:id>')
@login_required
def delete_demand(id):
    demand = MarketDemand.query.get_or_404(id)
    if demand.vendor_id != current_user.id:
        flash('Unauthorized action.', 'error')
        return redirect(url_for('vendor_dashboard'))
    
    db.session.delete(demand)
    db.session.commit()
    flash('Demand removed.', 'info')
    return redirect(url_for('vendor_dashboard'))

@app.route('/input/delete/<int:id>')
@login_required
def delete_input(id):
    agri_input = AgriInput.query.get_or_404(id)
    if agri_input.vendor_id != current_user.id:
        flash('Unauthorized action.', 'error')
        return redirect(url_for('vendor_dashboard'))
    
    db.session.delete(agri_input)
    db.session.commit()
    flash('Agri-Input removed.', 'info')
    return redirect(url_for('vendor_dashboard'))

# --- Logistics Routes ---

@app.route('/logistics')
def logistics_dashboard():
    transports = TransportService.query.order_by(TransportService.id.desc()).all()
    warehouses = WarehouseService.query.order_by(WarehouseService.id.desc()).all()
    return render_template('logistics.html', transports=transports, warehouses=warehouses)

@app.route('/logistics/transport/add', methods=['GET', 'POST'])
@login_required
def add_transport():
    if request.method == 'POST':
        provider = request.form.get('provider_name')
        vehicle = request.form.get('vehicle_type')
        capacity = request.form.get('capacity_tonnes')
        price = request.form.get('price_per_km')
        contact = request.form.get('contact_number')
        location = request.form.get('location_base')
        
        if provider and vehicle:
            new_transport = TransportService(
                user_id=current_user.id,
                provider_name=provider,
                vehicle_type=vehicle,
                capacity_tonnes=float(capacity),
                price_per_km=float(price),
                contact_number=contact,
                location_base=location
            )
            db.session.add(new_transport)
            db.session.commit()
            flash('Transport service listed successfully!', 'success')
            return redirect(url_for('logistics_dashboard'))
            
    return render_template('add_transport.html')

@app.route('/logistics/warehouse/add', methods=['GET', 'POST'])
@login_required
def add_warehouse():
    if request.method == 'POST':
        owner = request.form.get('owner_name')
        location = request.form.get('location')
        capacity = request.form.get('capacity_sqft')
        storage = request.form.get('storage_type')
        price = request.form.get('price_per_day')
        contact = request.form.get('contact_number')
        
        if owner and location:
            new_warehouse = WarehouseService(
                user_id=current_user.id,
                owner_name=owner,
                location=location,
                capacity_sqft=float(capacity),
                storage_type=storage,
                price_per_day=float(price),
                contact_number=contact
            )
            db.session.add(new_warehouse)
            db.session.commit()
            flash('Warehouse listed successfully!', 'success')
            return redirect(url_for('logistics_dashboard'))
            
    return render_template('add_warehouse.html')

@app.route('/subsidies')
def subsidies():
    category = request.args.get('category')
    if category:
        schemes = Subsidy.query.filter_by(category=category).all()
    else:
        schemes = Subsidy.query.all()
    return render_template('subsidies.html', schemes=schemes, selected_category=category)

@app.route('/banking', methods=['GET', 'POST'])
@login_required
def banking():
    if request.method == 'POST':
        scheme = request.form.get('scheme')
        # Simulate processing logic
        amount = 2000.0 if 'Bonus' in scheme else 6000.0
        
        new_tx = Transaction(
            user_id=current_user.id,
            amount=amount,
            description=f"Direct Benefit Transfer - {scheme}",
            status="Success"
        )
        db.session.add(new_tx)
        db.session.commit()
        
        flash(f'₹{amount} credited successfully to your linked bank account!', 'success')
        return redirect(url_for('banking'))

    start_date = datetime.utcnow() - timedelta(days=30)
    history = Transaction.query.filter_by(user_id=current_user.id).order_by(Transaction.timestamp.desc()).all()
    return render_template('banking.html', history=history)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

# Initial Setup
with app.app_context():
    # Only try to create if DB connection is successful
    try:
        db.create_all()
        
        # Seed Subsidies if empty
        if not Subsidy.query.first():
            schemes = [
                Subsidy(scheme_name="PM-KISAN Samman Nidhi", category="Financial Support", 
                        eligibility="Small & Marginal Farmers (Land < 2 Hectares)", 
                        benefit_amount="₹6,000 per year", govt_link="https://pmkisan.gov.in/"),
                Subsidy(scheme_name="Pradhan Mantri Fasal Bima Yojana (PMFBY)", category="Insurance", 
                        eligibility="Farmers with notified crops in notified areas", 
                        benefit_amount="Crop Insurance Coverage", govt_link="https://pmfby.gov.in/"),
                Subsidy(scheme_name="Sub-Mission on Agricultural Mechanization (SMAM)", category="Machinery", 
                        eligibility="All Farmers (Priority to SC/ST/Small Farmers)", 
                        benefit_amount="50-80% Subsidy on Machinery", govt_link="https://agrimachinery.nic.in/"),
                Subsidy(scheme_name="National Mission on Oilseeds and Oil Palm (NMOOP)", category="Seeds", 
                        eligibility="Farmers growing Oilseeds", 
                        benefit_amount="Seed Distribution & Minikit", govt_link="https://nmoop.gov.in/"),
                Subsidy(scheme_name="Kisan Credit Card (KCC)", category="Loan", 
                        eligibility="All Farmers, Fishers, Animal Husbandry", 
                        benefit_amount="Low Interest Loans (4%)", govt_link="https://sbi.co.in/web/agri-rural/agriculture-banking/crop-loan/kisan-credit-card")
            ]
            db.session.bulk_save_objects(schemes)
            db.session.commit()
            print("Seeded Subsidy Data.")
            
    except Exception as e:
        print(f"Database error (Is MySQL running?): {e}")

if __name__ == '__main__':
    app.run(debug=True)
