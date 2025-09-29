from flask import Flask, request, jsonify
from flask_cors import CORS
import json
import uuid
from datetime import datetime
import os

app = Flask(__name__)
CORS(app)

# In-memory storage for demo (in production, use a database)
orders = {}

@app.route('/api/payment/health', methods=['GET'])
def health_check():
    return jsonify({"status": "healthy", "timestamp": datetime.now().isoformat()})

@app.route('/api/payment/create-order', methods=['POST'])
def create_order():
    try:
        data = request.get_json()
        
        # Generate order ID
        order_id = str(uuid.uuid4())
        
        # Create order object
        order = {
            'id': order_id,
            'customer': data.get('customer', {}),
            'items': data.get('items', []),
            'total': data.get('total', 0),
            'status': 'pending',
            'created_at': datetime.now().isoformat()
        }
        
        # Store order
        orders[order_id] = order
        
        return jsonify({
            'success': True,
            'order_id': order_id,
            'order': order
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/api/payment/process-payment', methods=['POST'])
def process_payment():
    try:
        data = request.get_json()
        order_id = data.get('order_id')
        
        if not order_id or order_id not in orders:
            return jsonify({
                'success': False,
                'error': 'Order not found'
            }), 404
        
        # For demo purposes, simulate successful payment
        # In production, this would integrate with Square API
        orders[order_id]['status'] = 'completed'
        orders[order_id]['payment_completed_at'] = datetime.now().isoformat()
        
        return jsonify({
            'success': True,
            'order': orders[order_id],
            'message': 'Payment processed successfully'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/api/payment/order/<order_id>', methods=['GET'])
def get_order(order_id):
    try:
        if order_id not in orders:
            return jsonify({
                'success': False,
                'error': 'Order not found'
            }), 404
        
        return jsonify({
            'success': True,
            'order': orders[order_id]
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/api/payment/orders', methods=['GET'])
def get_all_orders():
    try:
        return jsonify({
            'success': True,
            'orders': list(orders.values())
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
