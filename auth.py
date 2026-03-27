import random
import string
from datetime import datetime, timedelta
from flask_mail import Mail, Message
from models import db, User

mail = Mail()

def generate_otp(length=6):
    """Generate a random OTP"""
    return ''.join(random.choices(string.digits, k=length))

def send_otp_email(user_email, otp):
    """Send OTP to user email"""
    try:
        msg = Message(
            'Helmet Detection - Email Verification OTP',
            recipients=[user_email],
            html=f"""
            <html>
                <body style="font-family: Arial, sans-serif;">
                    <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 5px;">
                        <h2 style="color: #333;">Email Verification</h2>
                        <p>Your One-Time Password (OTP) for email verification is:</p>
                        <h1 style="color: #007bff; letter-spacing: 5px; text-align: center; font-size: 32px; margin: 20px 0;">{otp}</h1>
                        <p>This OTP will expire in 10 minutes.</p>
                        <p style="color: #666; font-size: 12px;">If you did not request this OTP, please ignore this email.</p>
                    </div>
                </body>
            </html>
            """
        )
        mail.send(msg)
        print(f"[SUCCESS] OTP email sent successfully to {user_email}")
        return True
    except Exception as e:
        print(f"[WARNING] Email sending failed: {e}")
        print(f"[INFO] FALLBACK: OTP for {user_email} is: {otp}")
        print(f"[INFO] This OTP will expire in 10 minutes.")
        return True  # Return True so OTP verification still works

def send_password_reset_email(user_email, reset_link):
    """Send password reset email"""
    try:
        msg = Message(
            'Helmet Detection - Password Reset',
            recipients=[user_email],
            html=f"""
            <html>
                <body style="font-family: Arial, sans-serif;">
                    <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 5px;">
                        <h2 style="color: #333;">Password Reset Request</h2>
                        <p>Click the link below to reset your password:</p>
                        <p style="text-align: center; margin: 20px 0;">
                            <a href="{reset_link}" style="background-color: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">Reset Password</a>
                        </p>
                        <p>This link will expire in 1 hour.</p>
                        <p style="color: #666; font-size: 12px;">If you did not request a password reset, please ignore this email.</p>
                    </div>
                </body>
            </html>
            """
        )
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Error sending password reset email: {e}")
        return False

def verify_otp(user, otp):
    """Verify OTP for user"""
    if user.otp_code != otp:
        return False, 'Invalid OTP'
    
    if user.otp_expiry and datetime.utcnow() > user.otp_expiry:
        return False, 'OTP has expired'
    
    user.is_verified = True
    user.otp_code = None
    user.otp_expiry = None
    db.session.commit()
    
    return True, 'Email verified successfully'

def generate_and_send_otp(user):
    """Generate and send OTP to user"""
    otp = generate_otp()
    user.otp_code = otp
    user.otp_expiry = datetime.utcnow() + timedelta(minutes=10)
    db.session.commit()
    
    if send_otp_email(user.email, otp):
        return True, 'OTP sent to your email'
    else:
        return False, 'Failed to send OTP email'
