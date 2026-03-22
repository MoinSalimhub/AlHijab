from flask import Blueprint, request, jsonify, current_app, redirect, url_for
from flask_login import login_required, current_user
from models import db, Order
import hashlib
import json
from datetime import datetime
import uuid
import urllib.parse

payments_bp = Blueprint('payments', __name__)

# Configuration for JazzCash
JAZZCASH_MERCHANT_ID = "MC123456"
JAZZCASH_PASSWORD = "password123"
JAZZCASH_INTEGRITY_SALT = "1qaz2wsx"
JAZZCASH_RETURN_URL = "http://localhost:5000/api/payments/jazzcash/callback"
JAZZCASH_API_URL = "https://sandbox.jazzcash.com.pk/CustomerPortal/transactionmanagement/merchantform/"

# Configuration for EasyPaisa
EASYPAISA_STORE_ID = "STORE123"
EASYPAISA_HASH_KEY = "hashkey123"
EASYPAISA_RETURN_URL = "http://localhost:5000/api/payments/easypaisa/callback"
EASYPAISA_API_URL = "https://sandbox.easypaisa.com.pk/easypay/Index.aspx"

# Frontend URLs
FRONTEND_URL = "http://localhost:5173"

@payments_bp.route('/create-payment', methods=['POST'])
@login_required
def create_payment():
    """Create a new payment request"""
    try:
        data = request.get_json()
        
        if not data.get('order_id'):
            return jsonify({'error': 'Order ID is required'}), 400
        
        if not data.get('payment_method'):
            return jsonify({'error': 'Payment method is required'}), 400
        
        order = Order.query.get(data['order_id'])
        
        if not order:
            return jsonify({'error': 'Order not found'}), 404
        
        if order.user_id != current_user.id:
            return jsonify({'error': 'Access denied'}), 403
        
        payment_method = data['payment_method']
        
        if payment_method == 'jazzcash':
            return process_jazzcash_payment(order)
        elif payment_method == 'easypaisa':
            return process_easypaisa_payment(order)
        else:
            return jsonify({'error': 'Invalid payment method'}), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def process_jazzcash_payment(order):
    """Process payment through JazzCash"""
    try:
        # Generate transaction ID
        transaction_id = f"JC{datetime.now().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:6].upper()}"
        
        # Amount in paisa (multiply by 100)
        amount_in_paisa = str(int(order.total_amount * 100))
        
        # Prepare JazzCash request data
        jazzcash_data = {
            "pp_Version": "2.0",
            "pp_TxnType": "MPAY",
            "pp_Language": "EN",
            "pp_MerchantID": JAZZCASH_MERCHANT_ID,
            "pp_SubMerchantID": "",
            "pp_Password": JAZZCASH_PASSWORD,
            "pp_TxnRefNo": transaction_id,
            "pp_Amount": amount_in_paisa,
            "pp_TxnCurrency": "PKR",
            "pp_TxnDateTime": datetime.now().strftime('%Y%m%d%H%M%S'),
            "pp_BillReference": f"order_{order.id}",
            "pp_Description": f"Payment for Order #{order.order_number}",
            "pp_TxnExpiryDateTime": datetime.now().strftime('%Y%m%d%H%M%S'),
            "pp_ReturnURL": JAZZCASH_RETURN_URL,
            "pp_SecureHash": "",
            "ppmpf_1": str(order.id),
            "ppmpf_2": order.order_number,
            "ppmpf_3": current_user.email,
            "ppmpf_4": current_user.full_name or "",
            "ppmpf_5": current_user.phone or ""
        }
        
        # Generate secure hash
        hash_string = (
            f"{JAZZCASH_INTEGRITY_SALT}&"
            f"{jazzcash_data['pp_Amount']}&"
            f"{jazzcash_data['pp_BillReference']}&"
            f"{jazzcash_data['pp_Description']}&"
            f"{jazzcash_data['pp_Language']}&"
            f"{jazzcash_data['pp_MerchantID']}&"
            f"{jazzcash_data['pp_Password']}&"
            f"{jazzcash_data['pp_ReturnURL']}&"
            f"{jazzcash_data['pp_TxnCurrency']}&"
            f"{jazzcash_data['pp_TxnDateTime']}&"
            f"{jazzcash_data['pp_TxnExpiryDateTime']}&"
            f"{jazzcash_data['pp_TxnRefNo']}&"
            f"{jazzcash_data['pp_TxnType']}&"
            f"{jazzcash_data['pp_Version']}"
        )
        
        jazzcash_data['pp_SecureHash'] = hashlib.sha256(hash_string.encode()).hexdigest().upper()
        
        return jsonify({
            'success': True,
            'payment_method': 'jazzcash',
            'transaction_id': transaction_id,
            'payment_data': jazzcash_data,
            'gateway_url': JAZZCASH_API_URL,
            'order': order.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'JazzCash processing error: {str(e)}'}), 500

def process_easypaisa_payment(order):
    """Process payment through EasyPaisa"""
    try:
        # Generate transaction ID
        transaction_id = f"EP{datetime.now().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:6].upper()}"
        
        # Amount in paisa
        amount_in_paisa = str(int(order.total_amount * 100))
        
        # Prepare EasyPaisa request data
        easypaisa_data = {
            "storeId": EASYPAISA_STORE_ID,
            "orderId": f"order_{order.id}_{transaction_id}",
            "transactionAmount": amount_in_paisa,
            "transactionType": "InitialRequest",
            "mobileAccountNo": "",
            "emailAddress": current_user.email,
            "expiryDate": "",
            "encryptedHashRequest": "",
            "description": f"Payment for Order #{order.order_number}",
            "signature": "",
            "version": "2.0",
            "postBackURL": EASYPAISA_RETURN_URL
        }
        
        # Generate signature
        hash_string = (
            f"{EASYPAISA_STORE_ID}&"
            f"{easypaisa_data['orderId']}&"
            f"{amount_in_paisa}&"
            f"{EASYPAISA_RETURN_URL}&"
            f"{EASYPAISA_HASH_KEY}"
        )
        
        easypaisa_data['signature'] = hashlib.sha256(hash_string.encode()).hexdigest().upper()
        
        return jsonify({
            'success': True,
            'payment_method': 'easypaisa',
            'transaction_id': transaction_id,
            'payment_data': easypaisa_data,
            'gateway_url': EASYPAISA_API_URL,
            'order': order.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'EasyPaisa processing error: {str(e)}'}), 500

@payments_bp.route('/jazzcash/callback', methods=['POST'])
def jazzcash_callback():
    """Handle JazzCash payment callback"""
    try:
        data = request.form.to_dict()
        print("JazzCash callback received:", data)  # Debug log
        
        # Extract response data
        transaction_id = data.get('pp_TxnRefNo')
        response_code = data.get('pp_ResponseCode')
        response_message = data.get('pp_ResponseMessage')
        
        # Find order from ppmpf_1 which contains order ID
        order_id = data.get('ppmpf_1')
        
        if order_id:
            order = Order.query.get(int(order_id))
            if order:
                if response_code == '000':
                    order.payment_status = 'paid'
                    order.status = 'processing'
                    db.session.commit()
                    # Use 302 redirect with proper URL
                    return redirect(f"{FRONTEND_URL}/order-confirmation/{order_id}?payment=success", 302)
                else:
                    return redirect(f"{FRONTEND_URL}/checkout?payment=failed&reason={urllib.parse.quote(response_message or 'Payment failed')}", 302)
        
        return redirect(f"{FRONTEND_URL}/checkout?payment=failed", 302)
        
    except Exception as e:
        print(f"JazzCash callback error: {str(e)}")
        return redirect(f"{FRONTEND_URL}/checkout?payment=error&reason={urllib.parse.quote(str(e))}", 302)

@payments_bp.route('/easypaisa/callback', methods=['POST'])
def easypaisa_callback():
    """Handle EasyPaisa payment callback"""
    try:
        data = request.form.to_dict()
        print("EasyPaisa callback received:", data)  # Debug log
        
        # Extract response data
        order_ref = data.get('orderRefNumber')
        response_code = data.get('responseCode')
        response_message = data.get('responseMessage')
        
        # Extract order ID from order_ref (format: order_{order_id}_{transaction_id})
        if order_ref and order_ref.startswith('order_'):
            parts = order_ref.split('_')
            if len(parts) >= 2:
                order_id = parts[1]
                order = Order.query.get(int(order_id))
                if order:
                    if response_code == '0000':
                        order.payment_status = 'paid'
                        order.status = 'processing'
                        db.session.commit()
                        return redirect(f"{FRONTEND_URL}/order-confirmation/{order_id}?payment=success", 302)
                    else:
                        return redirect(f"{FRONTEND_URL}/checkout?payment=failed&reason={urllib.parse.quote(response_message or 'Payment failed')}", 302)
        
        return redirect(f"{FRONTEND_URL}/checkout?payment=failed", 302)
        
    except Exception as e:
        print(f"EasyPaisa callback error: {str(e)}")
        return redirect(f"{FRONTEND_URL}/checkout?payment=error&reason={urllib.parse.quote(str(e))}", 302)

@payments_bp.route('/status/<transaction_id>', methods=['GET'])
@login_required
def get_payment_status(transaction_id):
    """Check payment status"""
    try:
        # In a real implementation, you would query your payments table
        # For now, return mock status
        return jsonify({
            'transaction_id': transaction_id,
            'status': 'pending',
            'message': 'Payment is being processed'
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@payments_bp.route('/verify', methods=['POST'])
@login_required
def verify_payment():
    """Verify payment with order"""
    try:
        data = request.get_json()
        
        if not data.get('order_id'):
            return jsonify({'error': 'Order ID is required'}), 400
        
        order = Order.query.get(data['order_id'])
        
        if not order:
            return jsonify({'error': 'Order not found'}), 404
        
        if order.user_id != current_user.id and not current_user.is_admin:
            return jsonify({'error': 'Access denied'}), 403
        
        return jsonify({
            'order_id': order.id,
            'order_number': order.order_number,
            'payment_status': order.payment_status,
            'status': order.status,
            'total_amount': order.total_amount
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500