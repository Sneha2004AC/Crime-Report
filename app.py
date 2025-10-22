from flask import Flask, render_template, request, redirect, url_for, session, flash, send_from_directory
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os
import mysql.connector

# -------------------- CONFIG --------------------
app = Flask(__name__)
app.secret_key = 'your_secret_key_here'

app.config['UPLOAD_FOLDER'] = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

# -------------------- DB CONNECTION --------------------
def get_db_connection():
    return mysql.connector.connect(
        host='localhost',
        user='root',
        password='root@1234',
        database='crime_report_db'
    )

# -------------------- HELPER --------------------
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# -------------------- INIT DB --------------------
def init_db():
    try:
        conn = mysql.connector.connect(
            host='localhost',
            user='root',
            password='root@1234'
        )
        cur = conn.cursor()
        # Create database if not exists
        cur.execute("CREATE DATABASE IF NOT EXISTS crime_report_db")
        cur.execute("USE crime_report_db")

        # Create users table
        cur.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                email VARCHAR(100) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL,
                role VARCHAR(20) NOT NULL DEFAULT 'user'
            )
        ''')

        # Create crime_reports table
        cur.execute('''
            CREATE TABLE IF NOT EXISTS crime_reports (
                report_id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                crime_type VARCHAR(100) NOT NULL,
                description TEXT NOT NULL,
                location VARCHAR(255) NOT NULL,
                date_reported DATETIME NOT NULL,
                status VARCHAR(50) NOT NULL DEFAULT 'Open',
                image_path VARCHAR(255),
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        ''')

        # --- Add missing columns if they don’t exist ---
        cur.execute("SHOW COLUMNS FROM crime_reports LIKE 'admin_note'")
        if not cur.fetchone():
            cur.execute("ALTER TABLE crime_reports ADD COLUMN admin_note TEXT")

        cur.execute("SHOW COLUMNS FROM crime_reports LIKE 'admin_image'")
        if not cur.fetchone():
            cur.execute("ALTER TABLE crime_reports ADD COLUMN admin_image VARCHAR(255)")

        # Create default admin
        admin_email = 'admin@example.com'
        admin_pass = generate_password_hash('adminpass')
        cur.execute("SELECT * FROM users WHERE email=%s", (admin_email,))
        if not cur.fetchone():
            cur.execute(
                "INSERT INTO users (name,email,password,role) VALUES (%s,%s,%s,%s)",
                ('Admin', admin_email, admin_pass, 'admin')
            )
            print("✅ Admin created: admin@example.com / adminpass")

        conn.commit()
        cur.close()
        conn.close()
    except Exception as e:
        print("❌ Database initialization error:", e)


# -------------------- ROUTES --------------------
@app.route('/')
def index():
    return render_template('index.html')

# -------------------- REGISTER --------------------
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        name = request.form['name'].strip()
        email = request.form['email'].strip().lower()
        password = generate_password_hash(request.form['password'])

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE email=%s", (email,))
        if cur.fetchone():
            flash('Email already exists', 'danger')
            return redirect('/register')

        cur.execute("INSERT INTO users (name,email,password,role) VALUES (%s,%s,%s,%s)",
                    (name,email,password,'user'))
        conn.commit()
        conn.close()
        flash('Registration successful. Please login.', 'success')
        return redirect('/login')
    return render_template('register.html')

# -------------------- LOGIN --------------------
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        password = request.form['password']

        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM users WHERE email=%s", (email,))
        user = cur.fetchone()
        conn.close()

        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['user_id']
            session['role'] = user['role']
            session['name'] = user['name']
            # Removed flash message
            return redirect('/admin' if user['role']=='admin' else '/dashboard')
        
        flash('Invalid credentials', 'danger')  # Keep only for failed login
        return redirect('/login')
    return render_template('login.html')

# -------------------- LOGOUT --------------------
@app.route('/logout')
def logout():
    session.clear()
    # Removed flash message
    return redirect('/login')

# -------------------- USER DASHBOARD --------------------
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session or session['role'] != 'user':
        return redirect('/login')

    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM crime_reports WHERE user_id=%s ORDER BY date_reported DESC", (session['user_id'],))
    reports = cur.fetchall()
    conn.close()
    return render_template('dashboard.html', reports=reports)

# -------------------- USER REPORT CRIME --------------------
@app.route('/report', methods=['GET','POST'])
def report():
    if 'user_id' not in session:
        return redirect('/login')

    if request.method=='POST':
        crime_type = request.form['crime_type'].strip()
        description = request.form['description'].strip()
        location = request.form['location'].strip()
        date_reported = datetime.now()
        image_path = None

        if 'image' in request.files:
            file = request.files['image']
            if file and allowed_file(file.filename):
                filename = secure_filename(f"user_{datetime.utcnow().timestamp()}_{file.filename}")
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                image_path = filename

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute('''
            INSERT INTO crime_reports
            (user_id, crime_type, description, location, date_reported, image_path, status)
            VALUES (%s,%s,%s,%s,%s,%s,%s)
        ''', (session['user_id'], crime_type, description, location, date_reported, image_path, 'Open'))
        conn.commit()
        conn.close()
        flash('Crime report submitted successfully!', 'success')
        return redirect('/dashboard')
    return render_template('report_form.html')

# -------------------- VIEW REPORT USER --------------------
@app.route('/view_report/<int:report_id>')
def view_report(report_id):
    if 'user_id' not in session:
        return redirect('/login')

    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM crime_reports WHERE report_id=%s AND user_id=%s", (report_id, session['user_id']))
    rpt = cur.fetchone()
    conn.close()
    if not rpt:
        flash('Report not found or access denied', 'danger')
        return redirect('/dashboard')
    return render_template('view_report.html', rpt=rpt)

# -------------------- ADMIN DASHBOARD --------------------
@app.route('/admin')
def admin_dashboard():
    if session.get('role') != 'admin':
        return redirect('/login')

    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT c.*, u.name AS reporter_name 
        FROM crime_reports c 
        JOIN users u ON c.user_id = u.user_id 
        ORDER BY c.date_reported DESC
    """)
    reports = cur.fetchall()
    conn.close()
    
    # Do not flash any messages
    return render_template('admin_dashboard.html', reports=reports)

# -------------------- ADMIN UPDATE STATUS --------------------
@app.route('/admin/update_status', methods=['POST'])
def update_status():
    if session.get('role') != 'admin':
        return redirect('/login')

    report_id = request.form['report_id']
    status = request.form['status']
    admin_note = request.form.get('admin_note','').strip()
    admin_image = None

    if 'admin_image' in request.files:
        file = request.files['admin_image']
        if file and allowed_file(file.filename):
            filename = secure_filename(f"admin_{datetime.utcnow().timestamp()}_{file.filename}")
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            admin_image = filename

    conn = get_db_connection()
    cur = conn.cursor()

    if admin_image:
        cur.execute("UPDATE crime_reports SET status=%s, admin_note=%s, admin_image=%s WHERE report_id=%s",
                    (status, admin_note, admin_image, report_id))
    else:
        cur.execute("UPDATE crime_reports SET status=%s, admin_note=%s WHERE report_id=%s",
                    (status, admin_note, report_id))

    conn.commit()
    conn.close()
    flash('Case updated successfully!', 'success')
    return redirect('/admin')

# -------------------- SERVE UPLOADS --------------------
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# -------------------- MAIN --------------------
if __name__=='__main__':
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    init_db()
    app.run(debug=True)
