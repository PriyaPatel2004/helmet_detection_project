#!/usr/bin/env python
"""Create test users for testing the Helmet Detection System"""

import os
import sys
from app import app, db
from models import User

def create_test_users():
    """Create test users for testing"""
    with app.app_context():
        print("Creating test users...\n")
        
        test_users = [
            {
                'username': 'testuser1',
                'email': 'test1@example.com',
                'password': 'password123',
                'full_name': 'Test User One'
            },
            {
                'username': 'testuser2',
                'email': 'test2@example.com',
                'password': 'password456',
                'full_name': 'Test User Two'
            },
            {
                'username': 'admin',
                'email': 'admin@example.com',
                'password': 'admin1234',
                'full_name': 'Admin User'
            }
        ]
        
        for user_data in test_users:
            # Check if user already exists
            existing_user = User.query.filter_by(username=user_data['username']).first()
            if existing_user:
                print(f"[WARNING] User '{user_data['username']}' already exists - skipping")
                continue
            
            # Create user
            user = User(
                username=user_data['username'],
                email=user_data['email'],
                full_name=user_data['full_name']
            )
            user.set_password(user_data['password'])
            user.is_verified = True  # Mark as verified for testing
            
            db.session.add(user)
            db.session.commit()
            
            print(f"[SUCCESS] Created user:")
            print(f"   Username: {user_data['username']}")
            print(f"   Email: {user_data['email']}")
            print(f"   Password: {user_data['password']}")
            print(f"   Full Name: {user_data['full_name']}")
            print()
        
        print("="*50)
        print("Test users created successfully!")
        print("="*50)
        print("\n[INFO] You can now login with these credentials:")
        for user_data in test_users:
            print(f"\n  Username: {user_data['username']}")
            print(f"  Password: {user_data['password']}")

if __name__ == '__main__':
    try:
        create_test_users()
    except Exception as e:
        print(f"Error creating test users: {e}")
        sys.exit(1)
