from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import json

db = SQLAlchemy()

class Order(db.Model):
    __tablename__ = 'orders'
    
    id = db.Column(db.Integer, primary_key=True)
    order_number = db.Column(db.String(20), unique=True, nullable=False)
    
    # Customer Information
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(200), nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    
    # Order Details
    cart_items = db.Column(db.Text, nullable=False)  # JSON string of cart items
    total_amount = db.Column(db.Integer, nullable=False)  # Amount in cents
    
    # Payment Information
    square_payment_id = db.Column(db.String(100), nullable=True)
    payment_status = db.Column(db.String(20), default='pending')  # pending, completed, failed
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __init__(self, order_number, first_name, last_name, email, phone, cart_items, total_amount):
        self.order_number = order_number
        self.first_name = first_name
        self.last_name = last_name
        self.email = email
        self.phone = phone
        self.cart_items = json.dumps(cart_items)
        self.total_amount = total_amount
    
    def get_cart_items(self):
        """Return cart items as Python object"""
        return json.loads(self.cart_items)
    
    def set_cart_items(self, items):
        """Set cart items from Python object"""
        self.cart_items = json.dumps(items)
    
    def to_dict(self):
        """Convert order to dictionary for JSON response"""
        return {
            'id': self.id,
            'order_number': self.order_number,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'email': self.email,
            'phone': self.phone,
            'cart_items': self.get_cart_items(),
            'total_amount': self.total_amount,
            'total_amount_dollars': self.total_amount / 100,
            'square_payment_id': self.square_payment_id,
            'payment_status': self.payment_status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
