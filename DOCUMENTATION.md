# Project Documentation: Biometric Student Gate-Pass System

## Introduction
The Biometric Student Gate-Pass System was developed to enhance school security and automate student departure notifications. By replacing traditional paper-based passes with a fingerprint-based biometric system, the school can verify student identities with high accuracy and instantly notify parents when their children leave the premises. This project involved integrating specialized hardware (Futronic Scanner) with a modern web-based management interface.

## System Setup and Environment
The project was built using a **Python Flask** backend and a **MySQL** database, hosted within a **WAMP** server environment. The setup required a virtual environment to manage dependencies such as `opencv-python` for image processing, `mysql-connector-python` for database management, and `python-dotenv` for secure configuration. The application was designed to be portable, using environment variables in a `.env` file to manage sensitive credentials like database passwords and email API keys.

## Hardware Integration
One of the core challenges was integrating the **Futronic Fingerprint Scanner**. Since the scanner communicates via a low-level C++ DLL (`ftrScanAPI.dll`), we developed a custom **Python SDK Wrapper** using the `ctypes` library. This wrapper allows the Python backend to "talk" to the scanner hardware, handling device initialization, finger detection, and raw image capture. We ensured the system could enumerate connected devices and handle errors gracefully, such as when the scanner is disconnected or the drivers are not properly installed.

## Fingerprint Processing and Matching (The Study)
The "study" phase of this project focused on moving from simple simulated matching to real-world image-based biometric verification. We implemented an advanced matching model using **OpenCV**. 
*   **Capture:** When a student places their finger on the scanner, a raw 8-bit grayscale image is captured.
*   **Pre-processing:** To handle variations in scan quality (such as light or dark presses), we implemented **CLAHE (Contrast Limited Adaptive Histogram Equalization)**. This algorithm sharpens the ridges and improves the contrast of the fingerprint pattern.
*   **Feature Extraction:** We used the **ORB (Oriented FAST and Rotated BRIEF)** algorithm to detect unique "minutiae" or points on the fingerprint.
*   **Matching:** During verification, the system compares the live capture against the stored template using **Hamming Distance** matching. A threshold-based system (tuned to 10 good matches) determines if the student is verified.

## Notification System
A critical requirement was the instant notification of parents. We implemented an automated email system using the **SMTP protocol** with Gmail. After several iterations to overcome network restrictions, we successfully configured the system to use **Port 465 with SSL**. This ensures that as soon as a student's fingerprint is verified, a secure departure email is sent to the parent's registered address containing the student's name, matriculation number, and the exact timestamp of their departure.

## Data Management
The system provides a comprehensive management dashboard. Admin users can enroll students by capturing their details and fingerprints simultaneously. We also implemented a "Delete" functionality to allow for easy management of the student database. Every verification event is logged in a `verification_logs` table, providing a permanent audit trail of student movements.

## Use Case Summary
The system automates student departure notifications through the following workflow:

1. **Student Registration Phase**: Admin enrolls students by capturing their personal information (full name, matric number, department, parent contact details) along with their fingerprint template.

2. **Departure Verification Phase**: When a student places their finger on the scanner at the gate, the system captures their fingerprint and verifies it against the registered template.

3. **Parent Notification Phase**: Upon successful verification, the system automatically sends an email to the student's parent/guardian with:
   - Student's name and matriculation number
   - Exact departure time and date
   - Confirmation message

4. **Audit Trail**: Every verification event (successful or failed) is logged in the database for security and compliance purposes.

---

## Database Design

### Students Table
Stores registered student information and their biometric templates.

| Column | Type | Description |
|--------|------|-------------|
| `student_id` | INT (PK) | Unique identifier, auto-incremented |
| `full_name` | VARCHAR(255) | Student's full name |
| `matric_number` | VARCHAR(50) (UNIQUE) | Unique matriculation number for quick lookup |
| `department` | VARCHAR(100) | Student's department/faculty |
| `phone_number` | VARCHAR(20) | Student's contact number |
| `parent_email` | VARCHAR(255) | Parent/guardian email for notifications |
| `parent_phone` | VARCHAR(20) | Parent/guardian phone number |
| `fingerprint_template` | LONGBLOB | Base64-encoded fingerprint template from scanner |
| `created_at` | TIMESTAMP | Registration timestamp |

### Verification_logs Table
Audit trail of all verification attempts and successful departures.

| Column | Type | Description |
|--------|------|-------------|
| `log_id` | INT (PK) | Unique log identifier, auto-incremented |
| `student_id` | INT (FK) | Reference to Students table |
| `verification_status` | VARCHAR(20) | VERIFIED or FAILED |
| `departure_time` | TIME | Time of verification (HH:MM:SS) |
| `departure_date` | DATE | Date of verification (YYYY-MM-DD) |
| `email_sent` | BOOLEAN | Flag indicating if parent email was sent (1=success, 0=failed) |
| `timestamp` | TIMESTAMP | Server timestamp of the log entry |

---

## System Flowcharts

### Fingerprint Verification Flow (Main Process)
```
Student at Gate
    ↓
Place Finger on Scanner
    ↓
Scanner Captures Image
    ↓
Extract Fingerprint Template
    ↓
Send to Verification API
    ↓
Lookup Student by Matric Number
    ↓
[Student Found?]
    ├─ No → Show Error: Student Not Found
    └─ Yes → Compare Templates
        ↓
        Calculate Confidence Score
        ↓
        [Score >= 0.75?]
        ├─ No → Show: FINGERPRINT MISMATCH → Return to Scanner
        └─ Yes → VERIFIED
            ↓
            Log Verification in Database
            ↓
            Send Email to Parent
            ↓
            [Email Sent?]
            ├─ Success → Show Success + Email Sent
            └─ Failed → Show Warning: Verified but Email Failed
```

**Key Decision Points:**
- **Matric Number Lookup**: System must find student in database before comparing fingerprints
- **Confidence Threshold (0.75)**: Matching algorithm must achieve 75% confidence score
- **Email Notification**: Email delivery is logged separately to distinguish biometric verification from notification delivery

### Student Registration Flow
```
Admin Opens Registration
    ↓
Fill Student Details
    ├─ Full Name
    ├─ Matric Number
    ├─ Department
    ├─ Phone Number
    └─ Parent Email
    ↓
Capture Fingerprint
    ↓
Scanner Capture & Process
    ↓
Convert to Base64 Template
    ↓
Submit Registration
    ↓
Validate Data
    ↓
[All Fields Valid?]
    ├─ No → Show Validation Error → Return to Form
    └─ Yes → Insert into Students Table
        ↓
        Show Success Message
        ↓
        Display Updated Student List
```

---

## System Architecture & Components

| Component | Technology | Role |
|-----------|-----------|------|
| **Web Framework** | Flask (Python) | Handles HTTP requests, routing, session management |
| **Database** | MySQL | Stores student data and verification audit logs |
| **Hardware Interface** | DigitalPersona SDK (ctypes) | Communicates with fingerprint scanner hardware |
| **Email Service** | SMTP (Gmail Port 465) | Sends parent notification emails with SSL encryption |
| **Fingerprint Matching** | DigitalPersona Matcher (Hamming Distance) | Compares templates with configurable threshold |
| **Image Processing** | OpenCV | Preprocesses fingerprint images using CLAHE |
| **Server** | WAMP (Apache, PHP, MySQL) | Production hosting environment |

---

## Matching Algorithm Details

**Confidence Score Calculation:**
- The system compares two fingerprint templates using **Hamming Distance** matching
- Score ranges from 0.0 (no match) to 1.0 (perfect match)
- **Current Threshold: 0.75** (75% confidence required)
- Templates are compared at the minutiae level (unique ridge points)

**Factors Affecting Match Accuracy:**
- Finger placement variation (angle, pressure)
- Scan quality (lighting, sensor calibration)
- Environmental factors (temperature, humidity)
- Multiple scans of same finger can improve reliability

---

## Current Features

✅ **Enrollment**
- Capture student details and fingerprints
- Store biometric templates in database
- Display student roster

✅ **Verification**
- Real-time fingerprint matching at gate
- Configurable confidence threshold (currently 0.75)
- Instant verification feedback

✅ **Notifications**
- Automated parent email on successful departure
- Email includes student name, matric number, time, and date
- Email delivery status tracking

✅ **Administration**
- Admin login and dashboard
- View verification logs with student details
- Delete student records
- Real-time scanner status monitoring

✅ **Audit Trail**
- Complete verification log with timestamps
- Email delivery success/failure tracking
- Student movement history

---

## Threshold Tuning

The fingerprint matching threshold can be adjusted in `flask_app/scanner_api.py`:

- **0.65-0.70**: Very lenient (higher false positives)
- **0.75**: Current setting (balanced)
- **0.80-0.85**: Stricter (lower false positives, higher false negatives)
- **0.90+**: Very strict (original setting, may reject valid scans)

To adjust, modify the confidence check in the `/api/scanner/verify` endpoint.
