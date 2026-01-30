from flask import Flask, render_template, request, redirect, url_for, flash, session, request
from models import db, User, Funding, Application
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
from datetime import datetime
from config import Config


# Upload settings
UPLOAD_FOLDER = "uploads"
ALLOWED_EXTENSIONS = {"pdf", "doc", "docx", "txt", "jpg", "jpeg", "png"}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def register_routes(app):
    app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER)

    # -------------------------
    # FUNDING SUBMISSION (SPONSORS ONLY)
    # -------------------------

    # 🏠 Homepage Route
    @app.route('/')
    def home():
        return render_template('index.html')

    # 🔑 Login Route
    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if request.method == 'POST':
            email = request.form['email']
            password = request.form['password']
            
            user = User.query.filter_by(email=email).first()

            if user and check_password_hash(user.password, password):
                session['user_id'] = user.id  
                session['user_role'] = user.role  
                flash('Login successful!', 'success')

                if user.role == 'sponsor':
                    return redirect(url_for('sponsor_dashboard'))  
                
                elif user.role == 'entrepreneur':
                    return redirect(url_for('entrepreneur_dashboard')) 
                else:
                    return redirect(url_for('home')) 
             

            flash('Invalid email or password. Try again.', 'danger')

        return render_template('login.html')

    # 🖐️ Signup Route
    @app.route('/signup', methods=['GET', 'POST'])
    def signup():
        if request.method == 'POST':
            name = request.form['name']
            email = request.form['email']
            password = request.form['password']
            role = request.form['role']

            existing_user = User.query.filter_by(email=email).first()
            if existing_user:
                flash("Email already registered. Please log in.", "warning")
                return redirect(url_for('login'))

            hashed_password = generate_password_hash(password)  

            new_user = User(name=name, email=email, password=hashed_password, role=role)
            db.session.add(new_user)
            db.session.commit()

            flash("Signup successful! Please log in.", "success")  

            return redirect(url_for('login'))  

        return render_template('signup.html')

    # 🚪 Logout Route
    @app.route('/logout')
    def logout():
        session.clear()  
        flash('You have logged out.', 'info')
        return redirect(url_for('home'))

    # 💰 Funding Submission & Opportunities
    @app.route('/funding', methods=['GET', 'POST'])
    def funding():
        if 'user_id' not in session or session.get('user_role') != 'sponsor':
            return redirect(url_for('login'))

        if request.method == 'POST':
            funding_name = request.form['funding_name']
            funding_description = request.form.get('funding_description')
            funding_type = request.form['funding_type']
            amount = request.form['amount']
            category = request.form.get('category')
            region = request.form.get('region')
            status = request.form.get('status')
            date_posted = request.form.get('date_posted')
            closing_date = request.form.get('closing_date')

            # Handle File Upload
            attachment = request.files.get('attachment')
            filename = None
            if attachment and allowed_file(attachment.filename):
                filename = secure_filename(attachment.filename)
                attachment.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

            # Inside your funding route
            date_posted_str = request.form.get('date_posted')   # e.g., "2025-09-11"
            closing_date_str = request.form.get('closing_date') # e.g., "2025-10-11"

            # Convert to datetime
            date_posted = datetime.strptime(date_posted_str, '%Y-%m-%d') if date_posted_str else datetime.utcnow()
            closing_date = datetime.strptime(closing_date_str, '%Y-%m-%d') if closing_date_str else datetime.utcnow()


            new_funding = Funding(
                funding_name=funding_name,
                funding_description=funding_description,
                funding_type=funding_type,
                amount=amount,
                category=category,
                region=region,
                status=status,
                date_posted=date_posted,
                closing_date=closing_date,
                sponsor_id=session['user_id'],
                
                
            )

            db.session.add(new_funding)
            db.session.commit()

            flash("Funding added successfully!", "success")
            return redirect(url_for('sponsor_dashboard'))

        return render_template('funding.html')


    # 📢 Funding Opportunities Display
    @app.route('/funding_opportunities')
    def funding_opportunities():
        fundings = Funding.query.all()
        return render_template('funding_opportunities.html', fundings=fundings)
    
    @app.route('/entrepreneur_dashboard')
    def entrepreneur_dashboard():
        # ---------------------------------------------
        # 1️⃣ Verify entrepreneur is logged in
        # ---------------------------------------------
        if 'user_id' not in session or session.get('user_role') != 'entrepreneur':
            return redirect(url_for('login'))

        entrepreneur_id = session['user_id']
        entrepreneur = User.query.get(entrepreneur_id)

        # ---------------------------------------------
        # 2️⃣ Get ALL funding opportunities + pictures
        # ---------------------------------------------
        fundings = Funding.query.options(
            db.joinedload(Funding.pictures)  # Load pictures in same query
        ).all()

        # ---------------------------------------------
        # 3️⃣ Application filtering
        # ---------------------------------------------
        filter_status = request.args.get('status', 'all')

        query = Application.query.options(
            db.joinedload(Application.funding).joinedload(Funding.pictures)  # load funding + pictures
        ).filter_by(entrepreneur_id=entrepreneur_id)

        if filter_status.lower() != "all":
            query = query.filter_by(status=filter_status.capitalize())

        applications = query.all()

        # ---------------------------------------------
        # 4️⃣ Funding search filter
        # ---------------------------------------------
        search_query = request.args.get('search', '').strip()

        if search_query:
            fundings = Funding.query.filter(
                (Funding.funding_name.ilike(f'%{search_query}%')) |
                (Funding.funding_description.ilike(f'%{search_query}%')) |
                (Funding.funding_type.ilike(f'%{search_query}%'))
            ).options(db.joinedload(Funding.pictures)).all()

        # ---------------------------------------------
        # 5️⃣ Chart data
        # ---------------------------------------------
        approved_count = Application.query.filter_by(
            entrepreneur_id=entrepreneur_id, status="Approved"
        ).count()

        pending_count = Application.query.filter_by(
            entrepreneur_id=entrepreneur_id, status="Pending"
        ).count()

        rejected_count = Application.query.filter_by(
            entrepreneur_id=entrepreneur_id, status="Rejected"
        ).count()

        chart_data = {
            "approved": approved_count,
            "pending": pending_count,
            "rejected": rejected_count,
        }

        # ---------------------------------------------
        # 6️⃣ Render
        # ---------------------------------------------
        return render_template(
            'entrepreneur_dashboard.html',
            entrepreneur=entrepreneur,
            fundings=fundings,
            applications=applications,
            filter_status=filter_status,
            search_query=search_query,
            chart_data=chart_data
        )


    # 👥 Sponsor Dashboard Route


    @app.route('/sponsor_dashboard')
    def sponsor_dashboard():
        if 'user_id' not in session or session.get('user_role') != 'sponsor':
            return redirect(url_for('login'))

        sponsor_id = session['user_id']
        sponsor = User.query.get(sponsor_id)

        # Get only applications tied to this sponsor's fundings
        applications = Application.query.join(Funding).filter(
            Funding.sponsor_id == sponsor_id
        ).all()

        total_applications = len(applications)

        approved_count = Application.query.join(Funding).filter(
            Application.status == "Approved",
            Funding.sponsor_id == sponsor_id
        ).count()

        pending_count = Application.query.join(Funding).filter(
            Application.status == "Pending",
            Funding.sponsor_id == sponsor_id
        ).count()

        rejected_count = Application.query.join(Funding).filter(
            Application.status == "Rejected",
            Funding.sponsor_id == sponsor_id
        ).count()

        # Monthly stats
        months = []
        monthly_data = []

        for i in range(1, 12 + 1):
            months.append(datetime(2025, i, 1).strftime("%b"))

            monthly_data.append(
                Application.query.join(Funding).filter(
                    db.extract('month', Application.date_applied) == i,
                    Funding.sponsor_id == sponsor_id
                ).count()
            )

        return render_template(
            "sponsor_dashboard.html",
            sponsor=sponsor,
            applications=applications,
            total_applications=total_applications,
            approved_count=approved_count,
            pending_count=pending_count,
            rejected_count=rejected_count,
            months=months,
            monthly_data=monthly_data
        )



    # 🛠️ Manage Sponsor's Funding (Edit & Delete)
    # -------------------------
    # MANAGE FUNDING
    # -------------------------
    @app.route('/manage_funding')
    def manage_funding():
        if 'user_id' not in session or session.get('user_role') != 'sponsor':
            return redirect(url_for('login'))

        sponsor_id = session['user_id']

        # Filter fundings by sponsor_id
        sponsor_fundings = Funding.query.filter_by(sponsor_id=sponsor_id).all()

        return render_template('manage_funding.html', fundings=sponsor_fundings)

    
    # -------------------------
    # UPDATE FUNDING
    # -------------------------
    @app.route('/update_funding/<int:funding_id>', methods=['POST'])
    def update_funding(funding_id):
        funding = Funding.query.get_or_404(funding_id)

        # Update fields from form
        funding.funding_name = request.form['funding_name']
        funding.funding_type = request.form['funding_type']
        funding.amount = request.form['amount']
        funding.funding_description = request.form['funding_description']
        funding.company_description = request.form['company_description']
        funding.eligibility = request.form['eligibility']
        funding.documents_needed = request.form['documents_needed']
        funding.disbursement = request.form['disbursement']
        funding.reporting = request.form['reporting']
        funding.region = request.form['region']
        funding.status = request.form['status']
        funding.date_posted = request.form['date_posted']
        funding.closing_date = request.form['closing_date']

        # Handle optional file upload
        file = request.files.get('attachment')
        if file and file.filename != '':
            filename = secure_filename(file.filename)
            file.save(os.path.join('static/uploads', filename))
            funding.attachment = filename

        db.session.commit()
        flash("Funding updated successfully!", "success")
        return redirect(url_for('manage_funding'))

    # Route to render the edit funding page
    @app.route('/edit_funding/<int:funding_id>', methods=['GET', 'POST'])
    def edit_funding(funding_id):
        funding = Funding.query.get_or_404(funding_id)
        if request.method == 'POST':
            funding.funding_name = request.form['funding_name']
            funding.funding_description = request.form['funding_description']
            funding.funding_type = request.form['funding_type']
            funding.status = request.form['status']
            funding.amount = request.form['amount']
            funding.category = request.form['category']
            funding.region = request.form['region']
            funding.date_posted = request.form['date_posted']
            funding.closing_date = request.form['closing_date']

                    # Combine extra details into funding_description
            company_description = request.form['company_description']
            eligibility = request.form['eligibility']
            documents_needed = request.form['documents_needed']
            disbursement = request.form['disbursement']
            reporting = request.form['reporting']

            funding.funding_description = f"""
            Company Description: {company_description}
            Eligibility: {eligibility}
            Documents Needed: {documents_needed}
            Disbursement: {disbursement}
            Reporting Obligations: {reporting}
            """

           # Convert dates from string to datetime.date
            date_posted_str = request.form['date_posted']
            closing_date_str = request.form['closing_date']


            if date_posted_str:
                funding.date_posted = datetime.strptime(date_posted_str, "%Y-%m-%d").date()
            if closing_date_str:
                funding.closing_date = datetime.strptime(closing_date_str, "%Y-%m-%d").date()



            db.session.commit()
            flash('Funding updated successfully!', 'success')
            return redirect(url_for('manage_funding'))
        return render_template('edit_funding.html', funding=funding)

    @app.route('/delete_funding/<int:funding_id>', methods=['POST'])
    def delete_funding(funding_id):
        if 'user_id' not in session or session.get('user_role') != 'sponsor':
            flash('Unauthorized access.', 'danger')
            return redirect(url_for('home'))
        
        
        funding = Funding.query.get_or_404(funding_id)
        db.session.delete(funding)
        db.session.commit()
        flash('Funding deleted successfully!', 'success')
        return redirect(url_for('manage_funding'))

    # ✅ Manage Applications (For Sponsors)
    @app.route('/manage_applications')
    def manage_applications():
        if 'user_id' not in session or session.get('user_role') != 'sponsor':
            flash('Unauthorized access.', 'danger')
            return redirect(url_for('home'))

        sponsor_fundings = Funding.query.filter_by(sponsor_id=session['user_id']).all()
        funding_ids = [funding.id for funding in sponsor_fundings]
        applications = Application.query.filter(Application.funding_id.in_(funding_ids)).all()

        return render_template('manage_applications.html', applications=applications)

    # 🏆 Approve or Reject Application
    @app.route('/update_application/<int:application_id>', methods=['POST'])
    def update_application(application_id):
        if 'user_id' not in session or session.get('user_role') != 'sponsor':
            flash('Unauthorized access.', 'danger')
            return redirect(url_for('home'))

        application = Application.query.get_or_404(application_id)
        status = request.form.get('status')

        if status in ['approved', 'rejected']:
            application.status = status
            db.session.commit()
            flash(f'Application {status} successfully!', 'success')
        else:
            flash('Invalid status update.', 'danger')

        return redirect(url_for('manage_applications'))

    # 🛠️ Update Profile Route
    @app.route('/update_profile', methods=['GET', 'POST'])
    
    def update_profile():
        if 'user_id' not in session:
            flash('Please log in first.', 'warning')
            return redirect(url_for('login'))
        
        sponsor = User.query.get(session['user_id'])

        if request.method == 'POST':
            sponsor.name = request.form['name']
            sponsor.email = request.form['email']
            sponsor.company_name = request.form['company_name']
            sponsor.company_description = request.form['company_description']
            db.session.commit()
            flash('Profile updated successfully!', 'success')
            return redirect(url_for('sponsor_dashboard'))

        return render_template('update_profile.html', sponsor=sponsor)

    # ❌ Delete Account Route
    @app.route('/delete_account', methods=['POST'])
    def delete_account():
        if 'user_id' not in session:
            flash('Please log in first.', 'warning')
            return redirect(url_for('login'))

        user = User.query.get(session['user_id'])
        if user:
            db.session.delete(user)
            db.session.commit()
            session.clear()  
            flash('Your account has been deleted successfully.', 'success')

        return redirect(url_for('home'))

    @app.route('/about')
    def about():
        return render_template('about.html')

    @app.route('/contact')
    def contact():
        return render_template('contact.html')

    @app.route('/faq')
    def faq():
        return render_template('faq.html')
    

    # 👌 Apply for Funding Route
    # -------------------------
    # APPLICATION SUBMISSION (ENTREPRENEURS ONLY)
    # -------------------------
    @app.route('/apply_funding/<int:funding_id>', methods=['GET', 'POST'])
    def apply_funding(funding_id):
        funding = Funding.query.get_or_404(funding_id)

        if request.method == 'POST':
            full_name = request.form['full_name']
            phone_number = request.form['phone_number']
            email_address = request.form['email_address']
            business_name = request.form['business_name']
            business_description = request.form['business_description']
            motivation = request.form['motivation']

            # File handling
            file = request.files['document']
            if file and file.filename != '':
                filename = secure_filename(file.filename)
                upload_folder = os.path.join('uploads')
                os.makedirs(upload_folder, exist_ok=True)
                upload_path = os.path.join(upload_folder, filename)
                file.save(upload_path)

                # Save application to DB
                new_application = Application(
                    full_name=full_name,
                    phone_number=phone_number,
                    email_address=email_address,
                    business_name=business_name,
                    business_description=business_description,
                    motivation=motivation,
                    document_path=upload_path,
                    funding_id=funding.id
                )
                db.session.add(new_application)
                db.session.commit()

                flash("Application submitted successfully!", "success")
                return redirect(url_for('entrepreneur_dashboard'))

            flash("Please upload a valid document.", "danger")

        funding = Funding.query.get(funding_id)
        return render_template('apply_funding.html', funding=funding)



    @app.route('/grow_business')
    def grow_business():
        if 'user_id' not in session:
            flash("Please log in to access business growth resources.", "warning")
            return redirect(url_for('login'))

        # You can pass dynamic content if needed, e.g., funding tips, articles, or tutorials
        resources = [
            {"title": "Marketing Strategies", "link": "/resources/marketing"},
            {"title": "Financial Planning", "link": "/resources/finance"},
            {"title": "Scaling Your Business", "link": "/resources/scaling"},
            {"title": "Networking Opportunities", "link": "/resources/networking"}
        ]

        return render_template('grow_business.html', resources=resources)
    

        # ---------------- FUNDING DETAILS ----------------
    @app.route('/funding/<int:funding_id>')
    def funding_details(funding_id):
        funding = Funding.query.get_or_404(funding_id)
        return render_template('funding_details.html', funding=funding)
    

    
    @app.route('/application/<int:application_id>/approve')
    def approve_application(application_id):
        application = Application.query.get_or_404(application_id)
        application.status = "Approved"
        db.session.commit()
        flash("Application approved successfully!", "success")
        return redirect(url_for('sponsor_dashboard'))

    @app.route('/application/<int:application_id>/reject')
    def reject_application(application_id):
        application = Application.query.get_or_404(application_id)
        application.status = "Rejected"
        db.session.commit()
        flash("Application rejected.", "danger")
        return redirect(url_for('sponsor_dashboard'))
    
    
    @app.route('/application/<int:application_id>')
    def view_application(application_id):
        if 'user_id' not in session or session.get('user_role') != 'sponsor':
            flash("Unauthorized access.", "danger")
            return redirect(url_for('login'))

        application = Application.query.get_or_404(application_id)
        funding = Funding.query.get(application.funding_id)

        return render_template('view_application.html', application=application, funding=funding)


    @app.route('/filter_applications/<status>')
    def filter_applications(status):
        sponsor_id = session.get('user_id')

        if status == "all":
            apps = Application.query.filter_by(sponsor_id=sponsor_id).all()
        else:
            apps = Application.query.filter_by(sponsor_id=sponsor_id, status=status).all()

        return jsonify({
            "html": render_template("partials/application_cards.html", applications=apps),
            "counts": {
                "all": Application.query.filter_by(sponsor_id=sponsor_id).count(),
                "Pending": Application.query.filter_by(sponsor_id=sponsor_id, status="Pending").count(),
                "Approved": Application.query.filter_by(sponsor_id=sponsor_id, status="Approved").count(),
                "Rejected": Application.query.filter_by(sponsor_id=sponsor_id, status="Rejected").count()
            }
        })

    
