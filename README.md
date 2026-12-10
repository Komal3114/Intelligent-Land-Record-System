# Intelligent Land Record Digitalization and Validation System

An AI-assisted full-stack web application developed as a B.Tech Artificial Intelligence and Data Science major project. The system digitizes scanned land records, extracts important ownership and property information using OCR, validates extracted data through automated rules, and supports manual verification and report generation.

## 1. Project Overview

Traditional land records are often maintained in paper-based formats, making searching, verification, storage, and management difficult.

The **Intelligent Land Record Digitalization and Validation System (ILRDVS)** provides a digital solution for processing land documents. It combines image preprocessing, Optical Character Recognition (OCR), rule-based validation, and a web-based management portal.

### Key Features

- User registration and secure authentication.
- Role-based access control for administrators and data entry operators.
- Upload land documents in PDF, JPG, and PNG formats.
- Image enhancement using OpenCV.
- Text extraction using EasyOCR, PyMuPDF, and optional Tesseract.
- Automatic extraction of structured land-record information.
- Rule-based validation of extracted information.
- Detection of missing, inconsistent, and potentially incorrect fields.
- Manual verification and approval workflow.
- Land record management and search.
- Dashboard with document-processing statistics.
- PDF and CSV report generation.
- System settings and user management.

## 2. Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React.js, Vite, Tailwind CSS, HTML5, CSS3, JavaScript |
| UI Libraries | Recharts, Lucide React |
| Backend | Python 3.11, Flask, Flask-CORS |
| Database | SQLite, SQLAlchemy ORM |
| Authentication | JWT, bcrypt |
| Image Processing | OpenCV, NumPy, Pillow |
| OCR and Extraction | EasyOCR, PyMuPDF, pytesseract |
| Validation | Python, Regular Expressions, Rule-Based Logic |
| Report Generation | ReportLab, CSV |
| Testing | Pytest |

## 3. System Architecture

The application follows a frontend-backend architecture.

1. **Frontend:** Provides the user interface for authentication, document uploads, record management, verification, and analytics.
2. **Backend:** Handles API requests, authentication, document processing, OCR extraction, validation, and report generation.
3. **Database:** Stores user accounts, uploaded document information, extracted land records, verification history, and system settings.
4. **OCR Pipeline:** Processes uploaded documents, enhances images, extracts text, and identifies relevant land-record fields.
5. **Validation Engine:** Applies predefined rules to identify missing, inconsistent, or invalid information.

## 4. Project Structure

```text
land-record-system/
│
├── backend/
│   ├── app.py
│   ├── config.py
│   ├── models.py
│   │
│   ├── ocr/
│   │   ├── preprocessor.py
│   │   ├── parser.py
│   │   └── extractor.py
│   │
│   ├── validation/
│   │   └── validator.py
│   │
│   ├── routes/
│   │   ├── auth_routes.py
│   │   ├── document_routes.py
│   │   ├── record_routes.py
│   │   └── analytics_routes.py
│   │
│   ├── services/
│   │   ├── auth_utils.py
│   │   ├── report_service.py
│   │   └── seed_service.py
│   │
│   ├── tests/
│   │   └── test_system.py
│   │
│   ├── uploads/
│   └── database/
│
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   ├── context/
│   │   └── pages/
│   │
│   ├── package.json
│   └── vite.config.js
│
├── sample_documents/
├── requirements.txt
├── start_windows.ps1
└── README.md
```

## 5. System Requirements

Before running the application, install:

- Python 3.10 or later.
- Node.js 18 or later.
- npm.
- Visual Studio Code or another code editor.
- A modern web browser.

**Optional:** Tesseract OCR for Windows, if the Tesseract engine is enabled in the application settings.

## 6. Installation and Execution on Windows

### Step 1: Open the Project

Extract the project folder and open it in Visual Studio Code.

Open the integrated PowerShell terminal in the project root directory.

### Step 2: Set Up the Backend

Create a Python virtual environment:

```powershell
python -m venv backend\venv
```

Install the required dependencies:

```powershell
.\backend\venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Step 3: Start the Backend Server

Run:

```powershell
.\backend\venv\Scripts\python.exe backend\app.py
```

The Flask backend runs at:

```text
http://127.0.0.1:5000
```

Keep this terminal open while using the application.

### Step 4: Set Up the Frontend

Open a second PowerShell terminal and navigate to the frontend directory:

```powershell
cd frontend
```

Install frontend dependencies:

```powershell
npm install
```

### Step 5: Start the Frontend Server

Run:

```powershell
npm run dev
```

The frontend runs at:

```text
http://127.0.0.1:5173
```

Open this address in your browser to access the application.

**Note:** Run the backend and frontend in separate terminals. Both servers must remain active while using the application.

## 7. Default Login Credentials

The application provides predefined demonstration accounts for testing.

| Role | Username | Password |
|---|---|---|
| Administrator | `admin` | `Admin@123` |
| Data Entry Operator | `operator` | `Operator@123` |

### Role-Based Permissions

**Administrator**
- Access the complete dashboard.
- Manage users and system settings.
- Review and verify land records.
- Approve or reject records.
- Manage uploaded documents and records.

**Data Entry Operator**
- Upload land documents.
- Run OCR extraction.
- Review and edit extracted fields.
- View land records and analytics.

Newly registered users receive Data Entry Operator access by default.

*These are demonstration credentials. Change default passwords before any deployment beyond local testing.*

## 8. Sample Documents

The project includes sample land documents for testing the document-processing pipeline.

| Sample Document | Purpose |
|---|---|
| `sample_valid_land_record.pdf` | Tests extraction from a digital PDF containing land-record fields. |
| `sample_scanned_land_record.png` | Tests image preprocessing and OCR extraction. |
| `sample_incomplete_land_record.png` | Tests missing-field detection and manual verification. |

These documents are intended for demonstration and testing purposes.

## 9. OCR and Document Processing

The document-processing pipeline includes the following stages:

1. Document upload and format detection.
2. PDF text extraction or image processing.
3. Image enhancement using OpenCV.
4. OCR-based text recognition.
5. Structured field extraction using regular expressions and parsing rules.
6. Data validation and issue detection.
7. Storage of extracted information for further review.

OpenCV preprocessing techniques include:

- Image upscaling.
- CLAHE contrast enhancement.
- Noise reduction.
- Image deskewing.
- Adaptive thresholding.

The system uses OCR and rule-based extraction to identify land-record information. Extraction accuracy depends on document quality, language, handwriting, and record format.

## 10. Data Validation

The validation engine checks extracted information using predefined rules.

Examples of validation checks include:

- Missing mandatory fields.
- Invalid or negative land area.
- Inconsistent property information.
- Duplicate or potentially conflicting records.
- Incorrect or incomplete extracted values.

Records are categorized according to validation outcomes and may be sent for manual verification.

Automated validation is intended to assist the verification process; it does not replace official legal verification of land ownership.

## 11. Running Automated Tests

The project includes an automated test suite.

From the project root directory, execute:

```powershell
.\backend\venv\Scripts\python.exe -m pytest backend\tests\test_system.py -v
```

The test suite contains scenarios covering application functionality and important system workflows.

## 12. Limitations

- OCR accuracy depends on the quality and clarity of uploaded documents.
- Handwritten and damaged records may produce extraction errors.
- Different regional land-record formats can require additional parsing rules.
- Automated validation cannot independently establish legal ownership.
- Flagged records require human verification.
- OCR engines may require additional language models and configuration.

## 13. Future Enhancements

- Support for additional Indian regional languages.
- Improved handwriting recognition.
- Integration with authorized government land-record databases.
- GIS-based land parcel visualization.
- Advanced duplicate-record detection.
- Machine-learning-based document classification.
- Digital signatures and stronger verification workflows.
- Cloud deployment and scalable document storage.

## 14. Conclusion

The Intelligent Land Record Digitalization and Validation System demonstrates how artificial intelligence, OCR, image processing, and web technologies can support the digitization and management of traditional land records.

By combining automated extraction with rule-based validation and human verification, the system provides a structured approach to improving document accessibility, data consistency, and record-management efficiency.

---

**Project:** Intelligent Land Record Digitalization and Validation System  
**Domain:** Artificial Intelligence and Data Science  
**Application Type:** Full-Stack Web Application  
**Purpose:** Academic Major Project