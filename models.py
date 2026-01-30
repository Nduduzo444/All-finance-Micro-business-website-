from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from flask_login import mixins

db = SQLAlchemy()

# USER MODEL
class User(db.Model):
    __tablename__ = 'user'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(50), default='entrepreneur')
    date_created = db.Column(db.DateTime, default=datetime.utcnow)


# FUNDING MODEL
class Funding(db.Model):
    __tablename__ = 'funding'

    id = db.Column(db.Integer, primary_key=True)
    funding_name = db.Column(db.String(150), nullable=False)
    region = db.Column(db.String(50), nullable=False)
    funding_description = db.Column(db.Text, nullable=False)
    funding_type = db.Column(db.String(50), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default='Open')
    date_posted = db.Column(db.DateTime, default=datetime.utcnow)
    closing_date = db.Column(db.DateTime, default=datetime.utcnow)
    category = db.Column(db.String(50))
    
    sponsor_id = db.Column(db.Integer, db.ForeignKey('user.id'))

    # One-to-many → Funding → Applications
    applications = db.relationship('Application', backref='funding', lazy=True)

    pictures = db.relationship('FundingPicture', backref='funding', lazy=True)


# FUNDING PICTURES
class FundingPicture(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    picture_url = db.Column(db.String(255), nullable=False)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

    funding_id = db.Column(db.Integer, db.ForeignKey('funding.id'), nullable=False)


# APPLICATION MODEL
class Application(db.Model):
    __tablename__ = 'application'

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(150), nullable=False)
    phone_number = db.Column(db.String(20), nullable=False)
    email_address = db.Column(db.String(120), nullable=False)
    business_name = db.Column(db.String(150), nullable=False)
    business_description = db.Column(db.Text, nullable=False)
    motivation = db.Column(db.Text, nullable=False)
    document_path = db.Column(db.String(250), nullable=False)
    date_applied = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default="Pending")

    entrepreneur_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    funding_id = db.Column(db.Integer, db.ForeignKey('funding.id'), nullable=False)


    def __repr__(self):
        return f"<Application {self.full_name} - {self.funding_id}>"
