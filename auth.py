from flask import Blueprint, render_template, request, redirect, url_for, session

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        # Dummy authentication logic
        if email == "test@example.com" and password == "password":
            session['user'] = email  # Store user session
            return redirect(url_for('home'))  # Redirect to homepage
        else:
            return "Invalid credentials, try again!"
    return render_template('login.html')

@auth_bp.route('/signup')
def signup():
    return render_template('signup.html')

@auth_bp.route('/logout')
def logout():
    session.pop('user', None)  # Remove user session
    return redirect(url_for('home'))

def register_auth_routes(app):
    app.register_blueprint(auth_bp)
    app.secret_key = 'your_secret_key'  # Required for using session
