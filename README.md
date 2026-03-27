# Helmet Detection System

A web-based helmet detection system specifically designed for **two-wheeler riders** (motorcycles, scooters, bicycles). This application uses computer vision and deep learning to detect helmets in images and live webcam feeds, helping ensure road safety compliance.

## Features

- **User Authentication**
  - User registration and login
  - Email verification with OTP
  - Password management and change password functionality
  - Secure session management

- **Two-Wheeler Helmet Detection**
  - Real-time webcam detection optimized for rider helmets
  - Image file upload detection for motorcycle/scooter riders
  - Confidence scores for accurate detection
  - Detection history tracking per user

## Enhanced Accuracy Features

This system implements multiple techniques optimized for **two-wheeler rider helmet detection**:

### Multi-Method Ensemble Detection
- **YOLOv5 Model**: Primary deep learning-based detection (when available)
- **Computer Vision Analysis**: Color and shape-based detection using HSV/LAB color spaces
- **Shape Analysis**: Contour detection with solidity and circularity scoring
- **Ensemble Decision**: Weighted combination of all methods for final decision

### Advanced Image Processing
- **CLAHE Enhancement**: Contrast Limited Adaptive Histogram Equalization
- **Bilateral Filtering**: Noise reduction while keeping edges
- **Morphological Operations**: Cleaning and refining detection masks
- **Multi-threshold Edge Detection**: Canny edge detection with multiple thresholds

### Optimized for Two-Wheeler Riders
- **Helmet Shape Recognition**: Specifically tuned for motorcycle helmet shapes
- **Color Detection**: Optimized for common helmet colors (black, white, blue)
- **Size Filtering**: Appropriate sizing for rider helmets
- **Position Analysis**: Focus on head/helmet region for riders

- **User Dashboard**
  - Detection statistics
  - Real-time webcam stream
  - Image upload with preview
  - Detection history table
  - User profile management

## Technology Stack

- **Backend**: Python Flask, Flask-SQLAlchemy, Flask-Login, Flask-Mail
- **Frontend**: HTML5, CSS3, Bootstrap 5, JavaScript
- **Database**: SQLite
- **Computer Vision**: PyTorch, YOLOv5, OpenCV
- **Detection Model**: Custom trained helmet detection YOLOv5 model (best.pt)

## Installation

### Prerequisites
- Python 3.9 or higher
- pip (Python package manager)
- Webcam (for live detection)

### Setup Instructions

1. **Clone/Extract the project**
   ```bash
   cd helmet project
   ```

2. **Create a virtual environment (optional but recommended)**
   ```bash
   python -m venv venv
   ```

3. **Activate the virtual environment**
   - Windows:
     ```bash
     venv\Scripts\activate
     ```
   - Linux/Mac:
     ```bash
     source venv/bin/activate
     ```

4. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

5. **Initialize the database**
   ```bash
   python init_db.py
   ```

6. **Configure Email (Optional)**
   - Edit `.env` file with your email credentials
   - For Gmail: Use an App Password (not your regular password)
   - Leave default values if you want to skip email verification for development

## Running the Application

### On Windows
```bash
python app.py
```

Or double-click `run.bat`

### On Linux/Mac
```bash
python app.py
```

The application will start at: **http://localhost:5000**

## Usage

### First Time Setup
1. Go to http://localhost:5000
2. Click "Register here" to create an account
3. Enter username, email, and password
4. An OTP will be sent to your email (or shown in console if email not configured)
5. Verify OTP on the verification page

### Using the Dashboard
1. **Webcam Detection**
   - Click "Start Webcam" to access your camera
   - Click "Detect Frame" to analyze the current frame
   - View detection results showing helmet status and confidence

2. **Image Upload**
   - Drag and drop or click to upload an image
   - Preview appears before detection
   - Click "Detect Helmet" to analyze
   - View results with confidence score

3. **Detection History**
   - View all past detections
   - See detection type (webcam or upload)
   - Check confidence scores and timestamps

### Account Management
- Change password in the "Change Password" section
- View profile information in the dashboard

## Project Structure

```
helmet project/
├── app.py                 # Main Flask application
├── config.py              # Configuration settings
├── models.py              # Database models
├── auth.py                # Authentication logic
├── detection.py           # Helmet detection logic
├── init_db.py             # Database initialization
├── requirements.txt       # Python dependencies
├── .env                   # Environment variables
├── run.bat               # Windows startup script
├── best.pt/              # YOLOv5 trained model
├── uploads/              # Uploaded images and detections
├── templates/            # HTML templates
│   ├── base.html         # Base template
│   ├── login.html        # Login page
│   ├── register.html     # Registration page
│   ├── dashboard.html    # Main dashboard
│   └── change_password.html # Password change
└── static/               # Static files
    ├── css/
    │   └── style.css     # Styling
    └── js/
        └── detection.js  # JavaScript functionality
```

## Configuration

Edit `.env` file to configure:

```env
SECRET_KEY=your-secret-key
SQLALCHEMY_DATABASE_URI=sqlite:///helmet_detection.db
FLASK_ENV=development
FLASK_DEBUG=True

# Email Configuration
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password
```

## API Endpoints

### Authentication
- `POST /register` - User registration
- `POST /login` - User login
- `POST /verify-otp` - Verify OTP
- `GET /logout` - User logout

### Detection
- `POST /detect-image` - Upload and detect image
- `POST /detect-webcam` - Detect from webcam frame
- `GET /dashboard` - Main dashboard

### User Management
- `POST /change-password` - Change user password
- `GET /api/user/profile` - Get user profile
- `GET /api/detection/<id>` - Get detection details

## Detection Model

The application uses a custom-trained YOLO model (`best.pt`) for helmet detection.

- **Input**: Images or webcam frames
- **Output**: Detection results with bounding boxes and confidence scores
- **Classes**: Helmet (0), No Helmet (1)
- **Confidence Threshold**: 0.45
- **IOU Threshold**: 0.45

### Retraining the model

1. Prepare dataset structure:

```
data/helmet/
  images/train/
  images/val/
  labels/train/
  labels/val/
```

2. Create YOLO label files (`.txt`) with format `class x_center y_center width height` normalized.
3. Run training:

```
python train_yolo.py --data data/helmet --model yolov8n.pt --epochs 40 --batch 16 --imgsz 640
```

4. When complete, `best.pt` is copied to project root and used by app.

5. Restart Flask app:

```
python app.py
```

### Optional improvements
- Use `yolov8s.pt` or `yolov8m.pt` for better accuracy (GPU recommended).
- Increase epochs to 80+ for robust models.
- Use data augmentation in `ultralytics` options: `augment=True`, `mosaic=True`.

## Troubleshooting

### Database errors
```bash
# Delete the old database and reinitialize
rm helmet_detection.db
python init_db.py
```

### Port already in use
Change the port in `app.py`:
```python
app.run(debug=True, host='0.0.0.0', port=5001)  # Change 5000 to 5001
```

### Webcam not working
- Check browser permissions for camera access
- Try a different browser
- Ensure camera is not in use by another application

### Email not sending
- Check `.env` email configuration
- For Gmail, use an App Password, not your regular password
- Verify internet connection

## Security Notes

- This is a development application. For production, set `FLASK_DEBUG=False` and use a proper WSGI server
- Change `SECRET_KEY` in `.env` to a strong random value
- Use HTTPS in production
- Store sensitive data securely
- Implement rate limiting for API endpoints

## License

This project is provided as-is for educational purposes.

## Support

For issues or questions, please check:
1. The troubleshooting section above
2. Console error messages
3. Browser developer console (F12)

---

**Version**: 1.0.0  
**Last Updated**: 2024
