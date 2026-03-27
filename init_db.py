#!/usr/bin/env python
"""Initialize the database for the Helmet Detection System"""

import os
import sys
from app import app, db

def init_database():
    """Initialize the database"""
    with app.app_context():
        print("Creating database tables...")
        db.create_all()
        print("✓ Database tables created successfully!")
        
        # Create uploads folder
        os.makedirs('uploads', exist_ok=True)
        print("✓ Uploads folder created successfully!")
        
        print("\n" + "="*50)
        print("Database initialized successfully!")
        print("="*50)
        print("\nTo start the application, run:")
        print("  python app.py")
        print("\nThen open your browser to:")
        print("  http://localhost:5000")

if __name__ == '__main__':
    try:
        init_database()
    except Exception as e:
        print(f"Error initializing database: {e}")
        sys.exit(1)
