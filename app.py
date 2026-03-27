from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_cors import CORS
from werkzeug.utils import secure_filename
import os
import cv2
import base64
import numpy as np
from datetime import datetime
from io import BytesIO

from config import Config
from models import db, User, Detection
from auth import mail, generate_and_send_otp, verify_otp
from detection import get_detector

app = Flask(__name__)
app.config.from_object(Config)

# Initialize extensions
db.init_app(app)
mail.init_app(app)
CORS(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Please log in to access this page.'

# Create uploads directory if it doesn't exist
os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Routes
@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        try:
            data = request.get_json() if request.is_json else request.form.to_dict()
            username = (data.get('username') or '').strip().lower()  # Convert to lowercase
            email = (data.get('email') or '').strip().lower()  # Convert to lowercase
            password = data.get('password', '')
            full_name = (data.get('full_name') or '').strip()
            
            # Validate inputs
            if not username or not email or not password:
                return jsonify({'success': False, 'message': 'All fields are required'}), 400
            
            # Validate username format
            if len(username) < 3:
                return jsonify({'success': False, 'message': 'Username must be at least 3 characters'}), 400
            
            if not username.isalnum():
                return jsonify({'success': False, 'message': 'Username can only contain letters and numbers'}), 400
            
            # Check if username already exists (case-insensitive using lower())
            existing_by_username = db.session.query(User).filter(db.func.lower(User.username) == username).first()
            if existing_by_username:
                print(f"[ERROR] Registration Failed: Username '{username}' already exists")
                return jsonify({'success': False, 'message': f"Username '{username}' is already registered"}), 400
            
            # Check if email already exists (case-insensitive using lower())
            existing_by_email = db.session.query(User).filter(db.func.lower(User.email) == email).first()
            if existing_by_email:
                print(f"[ERROR] Registration Failed: Email '{email}' already exists")
                return jsonify({'success': False, 'message': f"Email '{email}' is already registered"}), 400
            
            # Validate password
            if len(password) < 6:
                return jsonify({'success': False, 'message': 'Password must be at least 6 characters'}), 400
            
            # Create user
            user = User(username=username, email=email, full_name=full_name)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            
            print(f"[SUCCESS] User created: {username} ({email})")
            
            # Generate and send OTP
            success, message = generate_and_send_otp(user)
            
            return jsonify({
                'success': True,
                'message': f'✅ Registration successful! Please log in with your credentials.',
                'user_id': user.id,
                'redirect': url_for('login')
            }), 200
            
        except Exception as e:
            print(f"[ERROR] Registration Error: {str(e)}")
            print(f"Error type: {type(e).__name__}")
            import traceback
            traceback.print_exc()
            db.session.rollback()
            return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500
    
    return render_template('register.html')

@app.route('/verify-otp', methods=['POST'])
def verify_otp_route():
    try:
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'message': 'Invalid JSON data'}), 400
        
        user_id = data.get('user_id')
        otp = data.get('otp', '')
        
        if not user_id or not otp:
            return jsonify({'success': False, 'message': 'user_id and otp are required'}), 400
        
        user = User.query.get(user_id)
        if not user:
            return jsonify({'success': False, 'message': 'User not found'}), 404
        
        success, message = verify_otp(user, otp)
        if success:
            login_user(user)
            user.last_login = datetime.utcnow()
            db.session.commit()
            return jsonify({'success': True, 'message': message, 'redirect': url_for('dashboard')}), 200
        
        return jsonify({'success': False, 'message': message}), 400
    
    except Exception as e:
        print(f"[ERROR] OTP Verification Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        try:
            data = request.get_json() if request.is_json else request.form.to_dict()
            username = (data.get('username') or '').strip().lower()  # Convert to lowercase
            password = data.get('password', '')
            
            if not username or not password:
                return jsonify({'success': False, 'message': 'Username and password are required'}), 400
            
            # Case-insensitive search using lower()
            user = db.session.query(User).filter(db.func.lower(User.username) == username).first()
            if not user or not user.check_password(password):
                print(f"[ERROR] Login Failed: Invalid credentials for '{username}'")
                return jsonify({'success': False, 'message': 'Invalid username or password'}), 401
            
            # Check if email is verified
            if not user.is_verified:
                print(f"[WARNING] User not verified: {username}")
                generate_and_send_otp(user)
                return jsonify({
                    'success': False,
                    'message': 'Email not verified. Check console for OTP or check your email.',
                    'require_otp': True,
                    'user_id': user.id
                }), 403
            
            login_user(user, remember=True)
            user.last_login = datetime.utcnow()
            db.session.commit()
            
            print(f"[SUCCESS] Login successful: {username}")
            return jsonify({'success': True, 'message': 'Login successful', 'redirect': url_for('dashboard')}), 200
        
        except Exception as e:
            print(f"[ERROR] Login Error: {str(e)}")
            print(f"Error type: {type(e).__name__}")
            import traceback
            traceback.print_exc()
            return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    detections = Detection.query.filter_by(user_id=current_user.id).order_by(Detection.created_at.desc()).limit(10).all()
    
    # Calculate stats
    all_detections = Detection.query.filter_by(user_id=current_user.id).all()
    total_helmets = 0
    total_no_helmets = 0
    
    for detection in all_detections:
        if detection.detection_type == 'video':
            # Parse video result: "helmets:X,no_helmets:Y"
            try:
                parts = detection.result.split(',')
                helmets_part = parts[0].split(':')[1]
                no_helmets_part = parts[1].split(':')[1]
                total_helmets += int(helmets_part)
                total_no_helmets += int(no_helmets_part)
            except:
                pass  # Skip invalid
        else:
            if detection.result == 'helmet':
                total_helmets += 1
            elif detection.result == 'no_helmet':
                total_no_helmets += 1
    
    stats = {
        'total_detections': len(all_detections),
        'helmet_detections': total_helmets,
        'no_helmet_detections': total_no_helmets,
    }
    return render_template('dashboard.html', detections=detections, stats=stats)

@app.route('/detect-image', methods=['POST'])
@login_required
def detect_image():
    """Handle image file upload detection"""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'message': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'message': 'No file selected'}), 400
        
        if not file.filename.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp')):
            return jsonify({'success': False, 'message': 'Invalid file format'}), 400
        
        filename = secure_filename(file.filename)
        if not filename:
            filename = 'uploaded_image'
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S_')
        filename = timestamp + filename
        filepath = os.path.join(Config.UPLOAD_FOLDER, filename)
        try:
            file.save(filepath)
        except Exception as e:
            print(f"[ERROR] detect_image file.save failed: {e}")
            import traceback; traceback.print_exc()
            return jsonify({'success': False, 'message': f'Error saving file: {str(e)}'}), 500
        
        # Run detection
        detector = get_detector()
        result = detector.detect_from_image(filepath)
        
        # Save detection to database
        detection = Detection(
            user_id=current_user.id,
            image_path=filepath,
            result=result['result'],
            confidence=result['confidence'],
            detection_type='upload'
        )
        db.session.add(detection)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'result': result['result'],
            'confidence': round(result['confidence'], 4),
            'message': f"Helmet detected!" if result['helmet_detected'] else "No helmet detected!",
            'detection_id': detection.id
        })
    
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/detect-webcam', methods=['POST'])
@login_required
def detect_webcam():
    """Handle webcam frame detection"""
    try:
        data = request.get_json()
        if 'frame' not in data:
            return jsonify({'success': False, 'message': 'No frame provided'}), 400
        
        # Decode base64 frame
        frame_data = data['frame'].split(',')[1] if ',' in data['frame'] else data['frame']
        try:
            frame_bytes = base64.b64decode(frame_data)
        except Exception as e:
            print(f"[ERROR] detect_webcam base64 decode failed: {e}")
            import traceback; traceback.print_exc()
            return jsonify({'success': False, 'message': 'Invalid base64 frame data'}), 400

        nparr = np.frombuffer(frame_bytes, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if frame is None:
            return jsonify({'success': False, 'message': 'Invalid frame'}), 400

        # Run detection
        detector = get_detector()
        result = detector.detect_from_cv2_frame(frame)

        # Ensure expected keys exist
        num_helmets = result.get('helmet_people', 1 if result.get('helmet_detected') else 0)
        num_no_helmets = result.get('no_helmet_people', 0 if result.get('helmet_detected') else 1)
        total_detections = result.get('num_detections', num_helmets + num_no_helmets)

        # Encode annotated frame
        annotated_frame = result.get('frame', frame)
        if annotated_frame is None:
            annotated_frame = frame

        success, buffer = cv2.imencode('.jpg', annotated_frame)
        if not success or buffer is None:
            return jsonify({'success': False, 'message': 'Failed to encode annotated frame'}), 500

        frame_base64 = base64.b64encode(buffer).decode()

        # Save to file
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        filename = f'webcam_{timestamp}.jpg'
        filepath = os.path.join(Config.UPLOAD_FOLDER, filename)
        try:
            cv2.imwrite(filepath, annotated_frame)
        except Exception as e:
            print(f"[ERROR] detect_webcam cv2.imwrite failed: {e}")
            import traceback; traceback.print_exc()
            return jsonify({'success': False, 'message': f'Error saving frame: {str(e)}'}), 500
        
        # Save detection to database
        detection = Detection(
            user_id=current_user.id,
            image_path=filepath,
            result=result['result'],
            confidence=result['confidence'],
            detection_type='webcam'
        )
        db.session.add(detection)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'result': result.get('result', 'unknown'),
            'confidence': round(result.get('confidence', 0.0), 4),
            'message': f"Detected {num_helmets} with helmets, {num_no_helmets} without helmets",
            'frame': f'data:image/jpeg;base64,{frame_base64}',
            'num_helmets': num_helmets,
            'num_no_helmets': num_no_helmets,
            'total_detections': total_detections,
            'detection_id': detection.id
        })
    
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.errorhandler(413)
def request_entity_too_large(error):
    return jsonify({'success': False, 'message': 'Uploaded file is too large. Please upload video smaller than 500MB.'}), 413

@app.route('/detect-video', methods=['POST'])
@login_required
def detect_video():
    """Handle video file upload detection"""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'message': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'message': 'No file selected'}), 400

        if file.content_length is not None and file.content_length > app.config.get('MAX_CONTENT_LENGTH', 500 * 1024 * 1024):
            return jsonify({'success': False, 'message': 'Uploaded file is too large. Please upload video smaller than 500MB.'}), 413

        if not file.filename.lower().endswith(('.mp4', '.avi', '.mov', '.mkv')):
            return jsonify({'success': False, 'message': 'Invalid file format'}), 400
        
        filename = secure_filename(file.filename)
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S_')
        filename = timestamp + filename
        filepath = os.path.join(Config.UPLOAD_FOLDER, filename)
        file.save(filepath)
        
        # Run detection
        detector = get_detector()
        result = detector.detect_from_video(filepath)
        
        if 'error' in result:
            return jsonify({'success': False, 'message': result['error']}), 500
        
        # Save detection to database (as video type)
        detection = Detection(
            user_id=current_user.id,
            image_path=filepath,  # reusing image_path for video
            result=f"helmets:{result['total_helmets']},no_helmets:{result['total_no_helmets']}",
            confidence=1.0,  # Not applicable
            detection_type='video'
        )
        db.session.add(detection)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'total_helmets': result['total_helmets'],
            'total_no_helmets': result['total_no_helmets'],
            'total_people': result['total_people'],
            'helmet_percentage': result.get('helmet_percentage', 0),
            'no_helmet_percentage': result.get('no_helmet_percentage', 0),
            'frames_processed': result['frames_processed'],
            'total_video_frames': result.get('total_video_frames', 0),
            'processing_ratio': result.get('processing_ratio', 'N/A'),
            'fps': result.get('fps', 0),
            'avg_helmet_confidence': result.get('avg_helmet_confidence', 0),
            'avg_no_helmet_confidence': result.get('avg_no_helmet_confidence', 0),
            'message': f"Video processed: {result['total_helmets']} with helmets ({result.get('helmet_percentage', 0)}%), {result['total_no_helmets']} without helmets ({result.get('no_helmet_percentage', 0)}%) - Total: {result['total_people']} people",
            'detection_id': detection.id,
            'detailed_results': result.get('detection_summary', {})
        })
    
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    if request.method == 'POST':
        data = request.get_json() if request.is_json else request.form
        current_password = data.get('current_password', '')
        new_password = data.get('new_password', '')
        confirm_password = data.get('confirm_password', '')
        
        if not current_user.check_password(current_password):
            return jsonify({'success': False, 'message': 'Current password is incorrect'}), 401
        
        if len(new_password) < 6:
            return jsonify({'success': False, 'message': 'New password must be at least 6 characters'}), 400
        
        if new_password != confirm_password:
            return jsonify({'success': False, 'message': 'Passwords do not match'}), 400
        
        current_user.set_password(new_password)
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'Password changed successfully'})
    
    return render_template('change_password.html')

@app.route('/api/user/profile')
@login_required
def get_user_profile():
    return jsonify({
        'id': current_user.id,
        'username': current_user.username,
        'email': current_user.email,
        'full_name': current_user.full_name,
        'is_verified': current_user.is_verified,
        'created_at': current_user.created_at.isoformat(),
        'last_login': current_user.last_login.isoformat() if current_user.last_login else None
    })

@app.route('/api/detection/<int:detection_id>')
@login_required
def get_detection(detection_id):
    detection = Detection.query.get(detection_id)
    if not detection or detection.user_id != current_user.id:
        return jsonify({'message': 'Detection not found'}), 404
    
    return jsonify({
        'id': detection.id,
        'result': detection.result,
        'confidence': detection.confidence,
        'detection_type': detection.detection_type,
        'created_at': detection.created_at.isoformat()
    })
@app.route('/stream')
@login_required
def stream():
    """Video streaming page"""
    return render_template('stream.html')

def generate_frames():
    """Generator function for video streaming with real-time helmet detection"""
    detector = get_detector()
    cap = cv2.VideoCapture(0)  # Use default webcam
    
    if not cap.isOpened():
        print("[ERROR] Could not open webcam")
        # Return a placeholder frame indicating no webcam
        placeholder = np.zeros((480, 640, 3), dtype=np.uint8)
        cv2.putText(placeholder, "No webcam detected", (50, 240), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        ret, buffer = cv2.imencode('.jpg', placeholder)
        if ret:
            frame_bytes = buffer.tobytes()
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
        return
    
    try:
        frame_count = 0
        while True:
            success, frame = cap.read()
            if not success:
                print("[WARNING] Failed to read frame from webcam")
                break
            
            frame_count += 1
            
            try:
                # Process frame for helmet detection
                result = detector.detect_from_cv2_frame(frame)
                
                # Get the annotated frame
                annotated_frame = result.get('frame', frame)
                if annotated_frame is None:
                    annotated_frame = frame
                
                # Add frame counter for debugging
                cv2.putText(annotated_frame, f"Frame: {frame_count}", (10, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                
                # Encode frame as JPEG
                ret, buffer = cv2.imencode('.jpg', annotated_frame)
                if not ret:
                    print("[WARNING] Failed to encode frame")
                    continue
                
                # Convert to bytes and yield
                frame_bytes = buffer.tobytes()
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
                
            except Exception as e:
                print(f"[ERROR] Frame processing error: {e}")
                # Return original frame if processing fails
                ret, buffer = cv2.imencode('.jpg', frame)
                if ret:
                    frame_bytes = buffer.tobytes()
                    yield (b'--frame\r\n'
                           b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            
    except Exception as e:
        print(f"[ERROR] Streaming error: {e}")
    finally:
        cap.release()
        print("[INFO] Webcam stream stopped")

@app.route('/video_feed')
@login_required
def video_feed():
    """Video streaming route"""
    return app.response_class(generate_frames(),
                             mimetype='multipart/x-mixed-replace; boundary=frame')
@app.route('/debug/users')
def debug_users():
    """View all registered users (DEVELOPMENT ONLY)"""
    try:
        users = User.query.all()
        users_data = []
        for user in users:
            users_data.append({
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'full_name': user.full_name,
                'is_verified': user.is_verified,
                'created_at': str(user.created_at),
                'last_login': str(user.last_login) if user.last_login else 'Never',
                'otp_code': user.otp_code,  # For testing
            })
        
        html = f"""
        <html>
        <head>
            <title>Debug - All Users</title>
            <style>
                body {{ font-family: Arial; margin: 20px; }}
                table {{ border-collapse: collapse; width: 100%; }}
                th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
                th {{ background-color: #4CAF50; color: white; }}
                tr:hover {{ background-color: #f5f5f5; }}
                .delete-btn {{ background-color: #f44336; color: white; padding: 5px 10px; cursor: pointer; }}
            </style>
        </head>
        <body>
            <h1>Registered Users ({len(users)})</h1>
            <table>
                <tr>
                    <th>ID</th>
                    <th>Username</th>
                    <th>Email</th>
                    <th>Full Name</th>
                    <th>Verified</th>
                    <th>Registered</th>
                    <th>Last Login</th>
                    <th>OTP (Testing)</th>
                </tr>
        """
        
        for user in users_data:
            verified = '✅ Yes' if user['is_verified'] else '❌ No'
            html += f"""
                <tr>
                    <td>{user['id']}</td>
                    <td>{user['username']}</td>
                    <td>{user['email']}</td>
                    <td>{user['full_name'] or 'N/A'}</td>
                    <td>{verified}</td>
                    <td>{user['created_at']}</td>
                    <td>{user['last_login']}</td>
                    <td><strong>{user['otp_code'] or 'N/A'}</strong></td>
                </tr>
            """
        
        html += """
            </table>
            <h2>Commands:</h2>
            <a href="/debug/reset-db" style="background-color: #f44336; color: white; padding: 10px; text-decoration: none; margin: 5px;">Clear All Data</a>
            <a href="/" style="background-color: #2196F3; color: white; padding: 10px; text-decoration: none; margin: 5px;">Go to Login</a>
        </body>
        </html>
        """
        return html
    except Exception as e:
        return f"Error: {str(e)}", 500

@app.route('/debug/reset-db')
def debug_reset_db():
    """Delete all users and detections (DEVELOPMENT ONLY)"""
    try:
        Detection.query.delete()
        User.query.delete()
        db.session.commit()
        return """
        <html>
        <body style="font-family: Arial; margin: 20px;">
            <h1>✅ Database Reset Complete!</h1>
            <p>All users and detections have been deleted.</p>
            <a href="/debug/users">View Users</a> | 
            <a href="/">Go to Login</a>
        </body>
        </html>
        """
    except Exception as e:
        return f"Error: {str(e)}", 500

@app.errorhandler(404)
def not_found(error):
    if request.accept_mimetypes.get('application/json'):
        return jsonify({'success': False, 'message': 'Not found'}), 404
    return jsonify({'message': 'Not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    if request.accept_mimetypes.get('application/json'):
        return jsonify({'success': False, 'message': 'Internal server error', 'error': str(error)}), 500
    return jsonify({'message': 'Internal server error'}), 500

@app.before_request
def before_request():
    """Ensure JSON content type for API endpoints"""
    if request.endpoint and request.method in ['POST', 'PUT', 'DELETE']:
        if request.path.startswith('/detect') or request.path.startswith('/verify') or request.path.startswith('/change-password') or request.path == '/login' and request.method == 'POST' or request.path == '/register' and request.method == 'POST':
            if not request.is_json and request.path in ['/verify-otp', '/detect-image', '/detect-webcam', '/change-password']:
                pass  # Allow form data for some endpoints

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, host='0.0.0.0', port=5000)
