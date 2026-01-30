import os

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'your_secret_key')
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'sqlite:///database.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False


        # Admin credentials
    ADMIN_USERNAME = "Administrator@gmail.com"
    ADMIN_PASSWORD = "Allfinance@123"

