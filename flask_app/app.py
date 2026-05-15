from flask import Flask, render_template, request, redirect, url_for, flash, session
import mysql.connector
import base64
import os
from dotenv import load_dotenv
import requests
from passlib.hash import bcrypt
from functools import wraps

# Import scanner API
try:
    from scanner_api import scanner_bp
except ImportError:
    scanner_bp = None

load_dotenv(override=True)

app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET', 'change-me')

# Register scanner API blueprint
if scanner_bp:
    app.register_blueprint(scanner_bp)

ADMIN_USERNAME = os.environ.get('ADMIN_USER', 'admin')
ADMIN_PASSWORD = os.environ.get('ADMIN_PASS', 'admin123')

DB_CONFIG = {
    'host': os.environ.get('DB_HOST', 'localhost'),
    'user': os.environ.get('DB_USER', 'root'),
    'password': os.environ.get('DB_PASSWORD', ''),
    'database': os.environ.get('DB_NAME', 'fingerprint_gate_pass')
}


def get_conn():
    return mysql.connector.connect(**DB_CONFIG)


def send_email(to_address, subject, html_body):
    # Simple SMTP send using env vars
    import smtplib
    from email.mime.text import MIMEText
    smtp_host = os.environ.get('SMTP_HOST', 'smtp.gmail.com')
    smtp_port = int(os.environ.get('SMTP_PORT', 465))
    smtp_user = os.environ.get('SMTP_USER')
    smtp_pass = os.environ.get('SMTP_PASS')
    msg = MIMEText(html_body, 'html')
    msg['Subject'] = subject
    msg['From'] = smtp_user
    msg['To'] = to_address
    try:
        app.logger.info(f"Attempting to send email via {smtp_host}:{smtp_port} as {smtp_user}")
        if smtp_port == 465:
            server = smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=20)
        else:
            server = smtplib.SMTP(smtp_host, smtp_port, timeout=20)
            server.starttls()
        server.login(smtp_user, smtp_pass)
        server.sendmail(smtp_user, [to_address], msg.as_string())
        server.quit()
        return True
    except Exception as e:
        app.logger.error('Email send failed: %s', e)
        return False


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


@app.route('/')
def index():
    if session.get('admin_logged_in'):
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if session.get('admin_logged_in'):
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            session['admin_username'] = username
            flash('Logged in successfully.', 'success')
            return redirect(url_for('dashboard'))
        flash('Invalid username or password.', 'error')

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'success')
    return redirect(url_for('login'))


@app.route('/dashboard')
@login_required
def dashboard():
    conn = get_conn()
    cursor = conn.cursor(dictionary=True)
    cursor.execute('SELECT COUNT(*) AS total_students FROM students')
    total_students = cursor.fetchone().get('total_students', 0)
    cursor.execute('SELECT COUNT(*) AS total_logs FROM verification_logs')
    total_logs = cursor.fetchone().get('total_logs', 0)
    cursor.execute(
        'SELECT vl.*, s.full_name, s.matric_number FROM verification_logs vl JOIN students s ON vl.student_id = s.student_id ORDER BY vl.log_id DESC LIMIT 10'
    )
    logs = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('dashboard.html', total_students=total_students, total_logs=total_logs, logs=logs)


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        matric_number = request.form.get('matric_number')
        department = request.form.get('department')
        phone_number = request.form.get('phone_number')
        parent_email = request.form.get('parent_email')
        parent_phone = request.form.get('parent_phone')
        fingerprint_template_b64 = request.form.get('fingerprint_template')

        # store base64 template directly
        try:
            conn = get_conn()
            cursor = conn.cursor()
            sql = ("INSERT INTO students (full_name, matric_number, department, phone_number, parent_email, parent_phone, fingerprint_template) "
                   "VALUES (%s, %s, %s, %s, %s, %s, %s)")
            cursor.execute(sql, (full_name, matric_number, department, phone_number, parent_email, parent_phone, fingerprint_template_b64))
            conn.commit()
            cursor.close()
            conn.close()
            flash('Enrollment Successful!', 'success')
            return redirect(url_for('register'))
        except Exception as e:
            flash('Error: ' + str(e), 'error')

    # GET -> list students
    conn = get_conn()
    cursor = conn.cursor(dictionary=True)
    cursor.execute('SELECT * FROM students ORDER BY student_id DESC')
    students = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('register.html', students=students)


@app.route('/delete_student/<int:student_id>', methods=['POST'])
@login_required
def delete_student(student_id):
    try:
        conn = get_conn()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM verification_logs WHERE student_id = %s', (student_id,))
        cursor.execute('DELETE FROM students WHERE student_id = %s', (student_id,))
        conn.commit()
        cursor.close()
        conn.close()
        flash('Student deleted successfully', 'success')
    except Exception as e:
        flash(f'Error deleting student: {e}', 'error')
    return redirect(url_for('register'))


@app.route('/verify', methods=['GET', 'POST'])
@login_required
def verify():
    if request.method == 'POST':
        matric_number = request.form.get('matric_number')
        fingerprint_template_b64 = request.form.get('fingerprint_template')

        conn = get_conn()
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT * FROM students WHERE matric_number = %s', (matric_number,))
        student = cursor.fetchone()
        if not student:
            flash('Matriculation number not found', 'error')
            cursor.close()
            conn.close()
            return redirect(url_for('verify'))

        # Use scanner API to verify fingerprints
        verified = False
        try:
            stored = student.get('fingerprint_template')
            fingerprint_template_b64 = request.form.get('fingerprint_template')
            
            # Ensure both templates are strings
            if isinstance(stored, bytes):
                stored = stored.decode('utf-8')
            if isinstance(fingerprint_template_b64, bytes):
                fingerprint_template_b64 = fingerprint_template_b64.decode('utf-8')
            
            # Use our scanner API to verify
            verify_url = 'http://127.0.0.1:5000/api/scanner/verify'
            res = requests.post(verify_url, json={'template1': stored, 'template2': fingerprint_template_b64}, timeout=5)
            if res.status_code == 200:
                j = res.json()
                verified = bool(j.get('match'))
            else:
                app.logger.error('Scanner API returned status %s', res.status_code)
        except Exception as e:
            app.logger.error('Error verifying fingerprint: %s', e)
            flash('Error verifying fingerprint. Please try again.', 'error')
            cursor.close()
            conn.close()
            return redirect(url_for('verify'))

        if verified:
            status = 'VERIFIED'
            # Time/date
            from datetime import datetime
            now = datetime.now()
            time = now.strftime('%H:%M:%S')
            date = now.strftime('%Y-%m-%d')
            
            # Send email to parent first
            subject = 'Student Departure Notification'
            body = f"<p>Dear Parent,</p><p>Your child <strong>{student['full_name']}</strong> (Matric No: <strong>{student['matric_number']}</strong>) has departed from school.</p><p>Time of Departure: <strong>{time}</strong><br>Date: <strong>{date}</strong></p><p>Regards,<br>Redeemer's University Gate-Pass System</p>"
            email_sent = send_email(student.get('parent_email'), subject, body)
            
            # insert log with email status
            cursor2 = conn.cursor()
            sql = 'INSERT INTO verification_logs (student_id, verification_status, departure_time, departure_date, email_sent) VALUES (%s, %s, %s, %s, %s)'
            cursor2.execute(sql, (student['student_id'], status, time, date, email_sent))
            conn.commit()
            cursor2.close()
            
            if email_sent:
                flash(f"Student Verified Successfully at {time} on {date}. Email notification sent to parent.", 'success')
            else:
                flash(f"Student Verified Successfully at {time} on {date}. However, email notification to parent failed.", 'warning')
        else:
            flash('Fingerprint does not match. NOT VERIFIED', 'error')

        cursor.close()
        conn.close()
        return redirect(url_for('verify'))

    # GET -> show logs
    conn = get_conn()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT vl.*, s.full_name, s.matric_number FROM verification_logs vl JOIN students s ON vl.student_id = s.student_id ORDER BY vl.log_id DESC")
    logs = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('verify.html', logs=logs)


if __name__ == '__main__':
    # Run on port 5000
    app.run(host='127.0.0.1', port=5000, debug=True)

