from flask import Blueprint, request, jsonify, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
import os
import uuid
from datetime import datetime

upload_bp = Blueprint('upload', __name__)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@upload_bp.route('', methods=['POST'])
@login_required
def upload_file():
    """Upload an image file"""
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['image']
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'File type not allowed'}), 400
        
        # Secure filename and add unique identifier
        original_filename = secure_filename(file.filename)
        file_extension = original_filename.rsplit('.', 1)[1].lower()
        new_filename = f"{uuid.uuid4().hex}_{datetime.now().strftime('%Y%m%d%H%M%S')}.{file_extension}"
        
        # Ensure upload directory exists
        upload_folder = current_app.config['UPLOAD_FOLDER']
        os.makedirs(upload_folder, exist_ok=True)
        
        # Save file
        file_path = os.path.join(upload_folder, new_filename)
        file.save(file_path)
        
        # Generate URL for the file (you might want to serve these via a static route)
        file_url = f"/uploads/{new_filename}"
        
        return jsonify({
            'success': True,
            'url': file_url,
            'filename': new_filename
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@upload_bp.route('/multiple', methods=['POST'])
@login_required
def upload_multiple():
    """Upload multiple image files"""
    try:
        if 'images' not in request.files:
            return jsonify({'error': 'No files provided'}), 400
        
        files = request.files.getlist('images')
        uploaded_urls = []
        
        for file in files:
            if file and allowed_file(file.filename):
                original_filename = secure_filename(file.filename)
                file_extension = original_filename.rsplit('.', 1)[1].lower()
                new_filename = f"{uuid.uuid4().hex}_{datetime.now().strftime('%Y%m%d%H%M%S')}.{file_extension}"
                
                upload_folder = current_app.config['UPLOAD_FOLDER']
                os.makedirs(upload_folder, exist_ok=True)
                
                file_path = os.path.join(upload_folder, new_filename)
                file.save(file_path)
                
                file_url = f"/uploads/{new_filename}"
                uploaded_urls.append(file_url)
        
        return jsonify({
            'success': True,
            'urls': uploaded_urls,
            'count': len(uploaded_urls)
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500