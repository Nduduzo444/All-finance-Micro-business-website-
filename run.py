from app import app, db

# Create all tables
with app.app_context():
    db.create_all()
    print("Database and all tables created successfully!")

if __name__ == '__main__':
    app.run(debug=True)
