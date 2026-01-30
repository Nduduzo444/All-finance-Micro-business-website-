from flask import Flask
from config import Config
from models import db, User, Funding
from flask_login import LoginManager
from routes import register_routes  # Import the function that registers routes

app = Flask(__name__)
app.config.from_object(Config)
app.secret_key = 'your_secret_key'  # Required for session management


db.init_app(app)  # Initialize database

# Register routes
register_routes(app)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()  # Ensure tables are created
    app.run(debug=True)

login_manager = LoginManager()
login_manager.login_view = 'login'   # Redirects to login if user not logged in
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))
