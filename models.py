from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False) 
    role = db.Column(db.String(20), nullable=False) 

class Customer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100),unique=True, nullable=False)
    location = db.Column(db.String(100))
    phone = db.Column(db.String(20))         
    map_link = db.Column(db.String(500))     
    
    # --- New Pricing Fields ---
    # This allows unique pricing per customer as requested
    price_g1_packed = db.Column(db.Float, default=0.0)
    price_g1_unpacked = db.Column(db.Float, default=0.0)
    price_g2_packed = db.Column(db.Float, default=0.0)
    price_g2_unpacked = db.Column(db.Float, default=0.0)
    price_darkosh = db.Column(db.Float, default=0.0)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    customer_id = db.Column(db.Integer, db.ForeignKey('customer.id'))
    driver_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    grade = db.Column(db.String(50))
    packaging = db.Column(db.String(20))
    color = db.Column(db.String(20))
    quantity_ordered = db.Column(db.Float)
    status = db.Column(db.String(20), default='Pending') 
    voucher_no = db.Column(db.String(50))      
    return_qty = db.Column(db.Float, default=0) 
    delivered_qty = db.Column(db.Float, default=0)
    total_money = db.Column(db.Float, default=0.0)
    payment_status = db.Column(db.String(20), default='Unpaid')
    
    customer = db.relationship('Customer', backref='orders')

class ProductPrice(db.Model):
    # You can keep this table for "Reference/Standard" prices, 
    # but the app will now use the prices inside the Customer table.
    id = db.Column(db.Integer, primary_key=True)
    grade = db.Column(db.String(50), nullable=False)
    packaging = db.Column(db.String(20))
    color = db.Column(db.String(20), nullable=False)
    price_per_unit = db.Column(db.Float, default=0.0)