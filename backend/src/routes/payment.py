from flask import Blueprint, request, jsonify
from src.models.order import db, Order
from square.client import Square, SquareEnvironment
from square.core.api_error import ApiError
from square.types import money, create_payment_response
import uuid
import os
from datetime import datetime

payment_bp = Blueprint('payment', __name__)

# Square Configuration
SQUARE_APPLICATION_ID = "sandbox-sq0idb-Zqn6ouoZlQKIT_IiASD0DQ"
SQUARE_ACCESS_TOKEN = "EAAAl9es-es3fk7Y91edSZwi7gwC5a7_lQXWqTi8SfSGk5eL6dhlao4B7yWsMU2x"
SQUARE_ENVIRONMENT = SquareEnvironment.SANDBOX  # Change to PRODUCTION for live

# Initialize Square client
client = Square(
    token=SQUARE_ACCESS_TOKEN,
    environment=SQUARE_ENVIRONMENT
)

def generate_order_number():
    """Generate a unique order number"""
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    random_suffix = str(uuid.uuid4())[:8].upper()
    return f"NYE-{timestamp}-{random_suffix}"

@payment_bp.route('/create-order', methods=['POST'])
def create_order():
    """Create a new order before payment"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['firstName', 'lastName', 'email', 'cartItems', 'totalAmount']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400
        
        # Generate order number
        order_number = generate_order_number()
        
        # Convert total amount to cents
        total_amount_cents = int(float(data['totalAmount']) * 100)
        
        # Create order
        order = Order(
            order_number=order_number,
            first_name=data['firstName'],
            last_name=data['lastName'],
            email=data['email'],
            phone=data.get('phone', ''),
            cart_items=data['cartItems'],
            total_amount=total_amount_cents
        )
        
        db.session.add(order)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'order': order.to_dict(),
            'square_application_id': SQUARE_APPLICATION_ID
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@payment_bp.route('/process-payment', methods=['POST'])
def process_payment():
    """Process payment with Square"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['orderId', 'sourceId']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400
        
        # Get order
        order = Order.query.get(data['orderId'])
        if not order:
            return jsonify({'error': 'Order not found'}), 404
        
        if order.payment_status == 'completed':
            return jsonify({'error': 'Order already paid'}), 400
        
        # Create payment request
        payments_api = client.payments
        
        # Create payment request body
        payment_request_body = {
            'source_id': data['sourceId'],
            'idempotency_key': str(uuid.uuid4()),
            'amount_money': {
                'amount': order.total_amount,
                'currency': 'USD'
            },
            'note': f"NYE 2026 Event Tickets - Order #{order.order_number}"
        }
        
        # Process payment
        result = payments_api.create_payment(payment_request_body)
        
        if result.is_success():
            payment = result.body.get('payment', {})
            
            # Update order with payment information
            order.square_payment_id = payment.get('id')
            order.payment_status = 'completed'
            order.updated_at = datetime.utcnow()
            
            db.session.commit()
            
            return jsonify({
                'success': True,
                'payment': {
                    'id': payment.get('id'),
                    'status': payment.get('status'),
                    'amount': payment.get('amount_money', {}).get('amount'),
                    'currency': payment.get('amount_money', {}).get('currency')
                },
                'order': order.to_dict()
            }), 200
            
        else:
            # Payment failed
            order.payment_status = 'failed'
            db.session.commit()
            
            errors = result.errors
            error_message = errors[0].get('detail', 'Payment failed') if errors else 'Payment failed'
            
            return jsonify({
                'success': False,
                'error': error_message,
                'errors': errors
            }), 400
            
    except ApiError as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': 'Payment processing failed',
            'errors': [{'detail': str(error)} for error in e.errors]
        }), 400
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@payment_bp.route('/order/<order_number>', methods=['GET'])
def get_order(order_number):
    """Get order details by order number"""
    try:
        order = Order.query.filter_by(order_number=order_number).first()
        if not order:
            return jsonify({'error': 'Order not found'}), 404
        
        return jsonify({
            'success': True,
            'order': order.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@payment_bp.route('/orders', methods=['GET'])
def get_orders():
    """Get all orders (for admin purposes)"""
    try:
        orders = Order.query.order_by(Order.created_at.desc()).all()
        return jsonify({
            'success': True,
            'orders': [order.to_dict() for order in orders]
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@payment_bp.route('/webhook', methods=['POST'])
def square_webhook():
    """Handle Square webhook notifications"""
    try:
        # This endpoint can be used for additional payment confirmations
        # For now, we'll just log the webhook data
        webhook_data = request.get_json()
        
        # In a production environment, you should verify the webhook signature
        # and process the webhook data accordingly
        
        return jsonify({'success': True}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
