# Fingerprint Gate-Pass System (Futronic + OpenCV)

This is a comprehensive biometric gate-pass system designed to manage student departures using a **Futronic Fingerprint Scanner**.

## 🚀 Key Features
- **Hardware Integration:** Real-time capture via Futronic SDK.
- **Biometric Matching:** OpenCV-based ORB feature matching with CLAHE ridge enhancement.
- **Parent Notifications:** Automatic departure emails sent via Gmail SMTP (SSL).
- **Admin Dashboard:** Manage student enrollments, view verification logs, and delete records.

## 🛠️ Setup Instructions

### 1. Prerequisites
- **WAMP Server:** Installed and running (for MySQL).
- **Scanner Drivers:** Ensure the Futronic scanner drivers are installed on your Windows machine.
- **Python 3.10+**

### 2. Installation
```powershell
# Create virtual environment
python -m venv .venv

# Activate virtual environment
.\.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r flask_app/requirements.txt
```

### 3. Configuration (`.env`)
Create or edit the `.env` file in the root directory:
```env
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=
DB_NAME=fingerprint_gate_pass

SMTP_HOST=smtp.gmail.com
SMTP_PORT=465
SMTP_USER=your-email@gmail.com
SMTP_PASS=your-app-password

ADMIN_USER=admin
ADMIN_PASS=admin123
```

### 4. Running the App
Start the Flask server:
```powershell
python flask_app/app.py
```
Visit `http://127.0.0.1:5000` in your browser.

## 🔍 How It Works
1. **Enrollment:** Go to the `/register` page. Fill in the student details and click **Capture Fingerprint**. The system uses the Futronic SDK to capture a high-resolution image, which is stored as a base64 template in the database.
2. **Verification:** Go to the `/verify` page. Input the student's Matric Number and scan their finger. 
3. **Matching:** The system retrieves the stored image and compares it against the new scan using **OpenCV feature matching**.
4. **Notification:** If the match is successful (threshold > 10 features), the student is marked as "Verified" and an email is instantly sent to the parent.

## 📂 Project Structure
- `flask_app/`: Main web application (routes, templates, static files).
- `flask_agent/`: Biometric core (Futronic SDK wrapper, OpenCV matching model).
- `ScanAPI_for_RD_1781/`: Vendor DLLs for the Futronic scanner.
- `DOCUMENTATION.md`: In-depth study and technical implementation details.
