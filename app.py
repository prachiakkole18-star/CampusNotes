import csv
import os
import uuid
import sqlite3
import zipfile
import hashlib
import requests

from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse, unquote

from flask import (
    Flask,
    render_template,
    request,
    send_from_directory,
    session,
    redirect,
    url_for,
    jsonify
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)


DEPARTMENT_SUBJECTS = {
    "CSE": {
        "First Year": {
            "Semester 1": [
                "Engineering Mathematics I",
                "Engineering Physics",
                "Engineering Chemistry",
                "Basic Electrical Engineering",
                "Programming for Problem Solving"
            ],
            "Semester 2": [
                "Engineering Mathematics II",
                "Engineering Mechanics",
                "Engineering Graphics",
                "Basic Electronics",
                "Python Programming"
            ]
        },
        "Second Year": {
            "Semester 3": [
                "Data Structures",
                "Object Oriented Programming",
                "Digital Logic Design",
                "Discrete Mathematics",
                "Computer Organization"
            ],
            "Semester 4": [
                "Database Management Systems",
                "Operating Systems",
                "Computer Networks",
                "Design and Analysis of Algorithms",
                "Software Engineering"
            ]
        },
        "Third Year": {
            "Semester 5": [
                "Theory of Computation",
                "Web Technology",
                "Artificial Intelligence",
                "Machine Learning",
                "Compiler Design"
            ],
            "Semester 6": [
                "Cloud Computing",
                "Cyber Security",
                "Data Mining",
                "Distributed Systems",
                "Mobile Application Development"
            ]
        },
        "Fourth Year": {
            "Semester 7": [
                "Deep Learning",
                "Internet of Things",
                "Big Data Analytics",
                "Elective I",
                "Project Work"
            ],
            "Semester 8": [
                "Major Project",
                "Professional Elective",
                "Industry Internship"
            ]
        }
    },

    "Civil": {
        "First Year": {
            "Semester 1": [
                "Engineering Mathematics I",
                "Engineering Physics",
                "Engineering Chemistry",
                "Engineering Mechanics",
                "Basic Electrical Engineering"
            ],
            "Semester 2": [
                "Engineering Mathematics II",
                "Engineering Graphics",
                "Building Materials",
                "Basic Surveying",
                "Environmental Science"
            ]
        },
        "Second Year": {
            "Semester 3": [
                "Surveying",
                "Strength of Materials",
                "Fluid Mechanics",
                "Building Construction",
                "Engineering Geology"
            ],
            "Semester 4": [
                "Structural Analysis",
                "Concrete Technology",
                "Geotechnical Engineering",
                "Hydraulics",
                "Transportation Engineering"
            ]
        },
        "Third Year": {
            "Semester 5": [
                "Design of Steel Structures",
                "Water Resources Engineering",
                "Environmental Engineering",
                "Quantity Surveying",
                "Foundation Engineering"
            ],
            "Semester 6": [
                "Design of RCC Structures",
                "Advanced Surveying",
                "Irrigation Engineering",
                "Highway Engineering",
                "Construction Management"
            ]
        },
        "Fourth Year": {
            "Semester 7": [
                "Earthquake Engineering",
                "Advanced Structural Design",
                "Town Planning",
                "Elective I",
                "Project Work"
            ],
            "Semester 8": [
                "Advanced Foundation Engineering",
                "Professional Elective",
                "Major Project",
                "Internship"
            ]
        }
    },

    "Mechanical": {
        "First Year": {
            "Semester 1": [
                "Engineering Mathematics I",
                "Engineering Physics",
                "Engineering Chemistry",
                "Engineering Mechanics",
                "Basic Electrical Engineering"
            ],
            "Semester 2": [
                "Engineering Mathematics II",
                "Engineering Graphics",
                "Workshop Practice",
                "Basic Electronics",
                "Programming for Problem Solving"
            ]
        },
        "Second Year": {
            "Semester 3": [
                "Thermodynamics",
                "Strength of Materials",
                "Manufacturing Technology",
                "Engineering Materials",
                "Fluid Mechanics"
            ],
            "Semester 4": [
                "Machine Drawing",
                "Theory of Machines",
                "Applied Thermodynamics",
                "Metrology",
                "Manufacturing Processes"
            ]
        },
        "Third Year": {
            "Semester 5": [
                "Machine Design",
                "Heat Transfer",
                "Dynamics of Machinery",
                "CAD/CAM",
                "Industrial Engineering"
            ],
            "Semester 6": [
                "Refrigeration and Air Conditioning",
                "Automobile Engineering",
                "Finite Element Analysis",
                "Production Planning",
                "Mechanical Vibrations"
            ]
        },
        "Fourth Year": {
            "Semester 7": [
                "Advanced Manufacturing",
                "Robotics",
                "Energy Engineering",
                "Elective I",
                "Project Work"
            ],
            "Semester 8": [
                "Industrial Automation",
                "Professional Elective",
                "Major Project",
                "Internship"
            ]
        }
    },

    "ENTC": {
        "First Year": {
            "Semester 1": [
                "Engineering Mathematics I",
                "Engineering Physics",
                "Engineering Chemistry",
                "Basic Electrical Engineering",
                "Programming for Problem Solving"
            ],
            "Semester 2": [
                "Engineering Mathematics II",
                "Basic Electronics",
                "Engineering Graphics",
                "Python Programming",
                "Engineering Mechanics"
            ]
        },
        "Second Year": {
            "Semester 3": [
                "Electronic Devices",
                "Digital Electronics",
                "Network Theory",
                "Signals and Systems",
                "Electronic Circuits"
            ],
            "Semester 4": [
                "Analog Communication",
                "Microprocessors",
                "Control Systems",
                "Electromagnetic Fields",
                "Linear Integrated Circuits"
            ]
        },
        "Third Year": {
            "Semester 5": [
                "Digital Signal Processing",
                "Microcontrollers",
                "Computer Networks",
                "Antenna and Wave Propagation",
                "VLSI Design"
            ],
            "Semester 6": [
                "Wireless Communication",
                "Embedded Systems",
                "Optical Communication",
                "Digital Communication",
                "Internet of Things"
            ]
        },
        "Fourth Year": {
            "Semester 7": [
                "Advanced Communication Systems",
                "RF Engineering",
                "Elective I",
                "Project Work"
            ],
            "Semester 8": [
                "Professional Elective",
                "Major Project",
                "Internship"
            ]
        }
    },

    "Electrical": {
        "First Year": {
            "Semester 1": [
                "Engineering Mathematics I",
                "Engineering Physics",
                "Engineering Chemistry",
                "Basic Electrical Engineering",
                "Programming for Problem Solving"
            ],
            "Semester 2": [
                "Engineering Mathematics II",
                "Engineering Mechanics",
                "Basic Electronics",
                "Engineering Graphics",
                "Python Programming"
            ]
        },
        "Second Year": {
            "Semester 3": [
                "Electrical Circuits",
                "Electrical Machines I",
                "Digital Electronics",
                "Electrical Measurements",
                "Electromagnetic Fields"
            ],
            "Semester 4": [
                "Electrical Machines II",
                "Power Systems I",
                "Analog Electronics",
                "Network Analysis",
                "Control Systems"
            ]
        },
        "Third Year": {
            "Semester 5": [
                "Power Systems II",
                "Power Electronics",
                "Electrical Drives",
                "Microcontrollers",
                "Electrical Machine Design"
            ],
            "Semester 6": [
                "Renewable Energy Systems",
                "Switchgear and Protection",
                "Electric Vehicles",
                "Industrial Automation",
                "High Voltage Engineering"
            ]
        },
        "Fourth Year": {
            "Semester 7": [
                "Smart Grid Technology",
                "Advanced Power Electronics",
                "Elective I",
                "Project Work"
            ],
            "Semester 8": [
                "Professional Elective",
                "Major Project",
                "Internship"
            ]
        }
    },

    "Mechatronics": {
        "First Year": {
            "Semester 1": [
                "Engineering Mathematics I",
                "Engineering Physics",
                "Engineering Chemistry",
                "Engineering Mechanics",
                "Basic Electrical Engineering"
            ],
            "Semester 2": [
                "Engineering Mathematics II",
                "Engineering Graphics",
                "Programming for Problem Solving",
                "Basic Electronics",
                "Workshop Practice"
            ]
        },
        "Second Year": {
            "Semester 3": [
                "Fundamentals of Mechatronics",
                "Sensors and Transducers",
                "Electrical Machines",
                "Engineering Materials",
                "Fluid Power Systems"
            ],
            "Semester 4": [
                "Microcontrollers",
                "Control Systems",
                "Mechanical Design",
                "Digital Electronics",
                "Manufacturing Technology"
            ]
        },
        "Third Year": {
            "Semester 5": [
                "Industrial Automation",
                "Robotics",
                "PLC Programming",
                "Computer Aided Design",
                "Embedded Systems"
            ],
            "Semester 6": [
                "Machine Vision",
                "Advanced Robotics",
                "Hydraulic and Pneumatic Systems",
                "Industrial IoT",
                "Control Engineering"
            ]
        },
        "Fourth Year": {
            "Semester 7": [
                "Autonomous Systems",
                "Smart Manufacturing",
                "Artificial Intelligence in Robotics",
                "Elective I",
                "Project Work"
            ],
            "Semester 8": [
                "Advanced Mechatronics",
                "Professional Elective",
                "Major Project",
                "Internship"
            ]
        }
    }
}



# ---------------- APPLICATION ----------------

app = Flask(__name__)

app.secret_key = "campusnotes_secret_key_123"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATABASE = os.path.join(BASE_DIR, "database.db")

UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
BULK_FOLDER = os.path.join(BASE_DIR, "bulk_uploads")

RIT_BASE_URL = "http://117.202.29.23:8080/jspui"
RIT_CSE_URL = RIT_BASE_URL + "/handle/1/23"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(BULK_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 110 * 1024 * 1024


ALLOWED_DEPARTMENTS = {
    "cse": "CSE",
    "entc": "ENTC",
    "mechanical": "Mechanical",
    "civil": "Civil",
    "electrical": "Electrical",
    "mechatronics" : "Mechatronics"
}

ALLOWED_YEARS = {
    "first year": "First Year",
    "second year": "Second Year",
    "third year": "Third Year",
    "fourth year": "Fourth Year"
}


# ---------------- DATABASE ----------------

def get_db():

    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    return conn



def create_database():

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS materials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject TEXT,
            material_type TEXT,
            filename TEXT,
            department TEXT,
            year TEXT,
            semester TEXT DEFAULT ''
        )
    """)

    # Add semester column to existing database
    cursor.execute("PRAGMA table_info(materials)")
    existing_columns = [row["name"] for row in cursor.fetchall()]

    if "semester" not in existing_columns:
        cursor.execute(
            "ALTER TABLE materials ADD COLUMN semester TEXT DEFAULT ''"
        )

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            roll TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


create_database()


# ---------------- FETCH RIT CSE PAPERS ----------------

def get_rit_cse_papers():

    papers = []

    try:
        response = requests.get(
            RIT_CSE_URL,
            timeout=20,
            headers={"User-Agent": "Mozilla/5.0"}
        )

        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        seen_urls = set()

        for link in soup.find_all("a", href=True):

            href = urljoin(RIT_CSE_URL, link["href"])
            parsed_url = urlparse(href)

            file_name = unquote(
                os.path.basename(parsed_url.path)
            )

            if (
                "/bitstream/" in parsed_url.path.lower()
                and file_name.lower().endswith(".pdf")
            ):

                if href in seen_urls:
                    continue

                seen_urls.add(href)

                name = link.get_text(strip=True) or file_name

                papers.append({
                    "name": name,
                    "url": href
                })

        print("RIT CSE Papers Found:", len(papers))

    except requests.RequestException as error:
        print("RIT Fetch Error:", error)

    return papers

# ---------------- HOME ----------------
@app.route("/")
def home():
    return redirect(url_for("register"))


# ---------------- REGISTER ----------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        roll = request.form.get("roll", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not name or not roll or not email or not password:
            return "Please fill all fields."

        if password != confirm_password:
            return "Passwords do not match."

        if not email.endswith("@gmail.com"):
            return "Please enter a Gmail address."

        hashed_password = generate_password_hash(password)

        conn = get_db()
        cursor = conn.cursor()

        try:

            cursor.execute("""
                INSERT INTO students
                (name, roll, email, password)
                VALUES (?, ?, ?, ?)
            """, (name, roll, email, hashed_password))

            conn.commit()
            conn.close()

            return redirect(url_for("login"))

        except sqlite3.IntegrityError:

            conn.close()

            return "Roll number or email already registered."

    return render_template("register.html")



# ---------------- LOGIN ----------------
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM students WHERE email = ?",
            (email,)
        )

        student = cursor.fetchone()
        conn.close()

        if student and check_password_hash(student["password"], password):

            session["student_id"] = student["id"]
            session["student_name"] = student["name"]

            return redirect(url_for("confirm_login"))

        return "Invalid email or password."

    return render_template("login.html")
# ---------------- CONFIRM LOGIN ----------------

@app.route("/confirm-login")
def confirm_login():

    if "student_id" not in session:
        return redirect(url_for("login"))

    return render_template("confirm_login.html")

# ---------------- DASHBOARD ----------------

@app.route("/dashboard")
def dashboard():

    if "student_id" not in session:
        return redirect(url_for("login"))

    return render_template("dashboard.html")


# ---------------- NOTES ----------------

@app.route("/notes")
def notes():

    if "student_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM materials
        WHERE LOWER(TRIM(material_type)) = 'notes'
        ORDER BY department, year, subject
    """)

    materials = cursor.fetchall()

    conn.close()

    return render_template(
        "notes.html",
        materials=materials
    )



# ---------------- PYQS ----------------

@app.route("/pyqs")
def pyqs():

    if "student_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM materials
        WHERE LOWER(TRIM(material_type)) = 'pyqs'
        ORDER BY department, year, subject
    """)

    materials = cursor.fetchall()
    conn.close()

    rit_papers = get_rit_cse_papers()

    return render_template(
        "pyqs.html",
        materials=materials,
        rit_papers=rit_papers
    )



# ---------------- SEARCH ----------------


@app.route("/search", methods=["GET", "POST"])
def search():

    if "student_id" not in session:
        return redirect(url_for("login"))

    material_type = request.values.get("material_type", "All").strip() or "All"
    subject = request.values.get("subject", "All").strip() or "All"
    department = request.values.get("department", "All").strip() or "All"
    year = request.values.get("year", "All").strip() or "All"
    semester = request.values.get("semester", "All").strip() or "All"

    conn = get_db()
    cursor = conn.cursor()

    query = "SELECT * FROM materials WHERE 1=1"
    values = []

    if material_type != "All":
        query += " AND LOWER(TRIM(material_type)) = LOWER(TRIM(?))"
        values.append(material_type)

    if subject != "All":
        query += " AND LOWER(TRIM(subject)) = LOWER(TRIM(?))"
        values.append(subject)

    if department != "All":
        query += " AND LOWER(TRIM(department)) = LOWER(TRIM(?))"
        values.append(department)

    if year != "All":
        query += " AND LOWER(TRIM(year)) = LOWER(TRIM(?))"
        values.append(year)
    if semester != "All":
        query += " AND LOWER(TRIM(semester)) = LOWER(TRIM(?))"
        values.append(semester)

    query += " ORDER BY department, year, subject"

    cursor.execute(query, values)
    materials = cursor.fetchall()
    conn.close()

    return render_template(
        "search.html",
        materials=materials,
        material_type=material_type,
        subject=subject,
        department=department,
        year=year,
        semester=semester,
        department_subjects=DEPARTMENT_SUBJECTS
    )


# ---------------- SINGLE PDF UPLOAD ----------------


@app.route("/upload", methods=["GET", "POST"])
def upload():

    if "student_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        subject = request.form.get("subject", "").strip()
        material_type = request.form.get("material_type", "").strip()
        department = request.form.get("department", "").strip()
        year = request.form.get("year", "").strip()
        semester = request.form.get("semester", "").strip()
        file = request.files.get("file")

        if not subject or not material_type or not department or not year or not semester:
            return "Please fill all fields."

        if material_type.lower() not in ["notes", "pyqs"]:
            return "Invalid material type."

        if department.lower() not in ALLOWED_DEPARTMENTS:
            return "Invalid department."

        if year.lower() not in ALLOWED_YEARS:
            return "Invalid year."

        if semester not in [f"Semester {i}" for i in range(1, 9)]:
            return "Invalid semester."

        department_name = ALLOWED_DEPARTMENTS[department.lower()]
        year_name = ALLOWED_YEARS[year.lower()]

        allowed_subjects = DEPARTMENT_SUBJECTS.get(
            department_name, {}
        ).get(year_name, {}).get(semester, [])

        if subject not in allowed_subjects:
            return "Invalid subject for selected department, year and semester."

        if not file or not file.filename:
            return "Please select a PDF file."

        if not file.filename.lower().endswith(".pdf"):
            return "Only PDF files are allowed."

        file_data = file.read()

        if not file_data.startswith(b"%PDF-"):
            return "The selected file is not a valid PDF."

        filename = str(uuid.uuid4()) + ".pdf"

        file_path = os.path.join(UPLOAD_FOLDER, filename)

        with open(file_path, "wb") as destination:
            destination.write(file_data)

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO materials
            (subject, material_type, filename, department, year, semester)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            subject,
            material_type.title(),
            filename,
            ALLOWED_DEPARTMENTS[department.lower()],
            ALLOWED_YEARS[year.lower()],
            semester
        ))

        conn.commit()
        conn.close()

        return "PDF uploaded successfully!"

    return render_template("upload.html")

# ---------------- ZIP BULK UPLOAD ----------------

@app.route("/bulk-upload", methods=["GET", "POST"])
def bulk_upload():

    if "student_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        zip_file = request.files.get("zipfile")

        if not zip_file or not zip_file.filename.lower().endswith(".zip"):
            return "Please select a ZIP file."

        zip_path = os.path.join(
            BULK_FOLDER,
            str(uuid.uuid4()) + ".zip"
        )

        zip_file.save(zip_path)

        uploaded = 0
        skipped = 0
        created_files = []

        conn = None

        try:

            if not zipfile.is_zipfile(zip_path):
                return "Invalid ZIP file."

            with zipfile.ZipFile(zip_path, "r") as archive:

                infos = archive.infolist()

                total_size = sum(item.file_size for item in infos)

                if total_size > 100 * 1024 * 1024:
                    return "ZIP contents exceed the 100 MB limit."

                conn = get_db()
                cursor = conn.cursor()

                cursor.execute("SELECT filename FROM materials")
                existing_rows = cursor.fetchall()

                existing_hashes = set()

                for row in existing_rows:

                    old_path = os.path.join(
                        UPLOAD_FOLDER,
                        row["filename"]
                    )

                    if os.path.isfile(old_path):

                        with open(old_path, "rb") as old_file:
                            old_hash = hashlib.sha256(
                                old_file.read()
                            ).hexdigest()

                        existing_hashes.add(old_hash)

                for item in infos:

                    if item.is_dir():
                        continue

                    if not item.filename.lower().endswith(".pdf"):
                        skipped += 1
                        continue

                    path = item.filename.replace("\\", "/")
                    parts = path.split("/")



                    if path.startswith("/") or ".." in parts:
                        skipped += 1
                        continue

                    if parts and parts[0].lower() == "bulk_materials":
                        parts = parts[1:]

                    # New folder structure has 6 parts
                    if len(parts) != 6:
                        skipped += 1
                        continue

                    department = parts[0].strip()
                    year = parts[1].strip()
                    semester = parts[2].strip()
                    subject = parts[3].strip()
                    category = parts[4].strip().lower()

                    # Check category
                    if category not in ["notes", "pyqs"]:
                        skipped += 1
                        continue

                    # Check department
                    if department.lower() not in ALLOWED_DEPARTMENTS:
                        skipped += 1
                        continue

                    # Check year
                    if year.lower() not in ALLOWED_YEARS:
                        skipped += 1
                        continue

                    # Check semester
                    if semester.lower() not in [
                        f"semester {i}" for i in range(1, 9)
                    ]:
                        skipped += 1
                        continue

                    # Get correct department, year and semester
                    department_name = ALLOWED_DEPARTMENTS[
                        department.lower()
                    ]

                    year_name = ALLOWED_YEARS[
                        year.lower()
                    ]

                    semester_name = f"Semester {int(semester.split()[-1])}"

                    # Check subject
                    allowed_subjects = DEPARTMENT_SUBJECTS.get(
                        department_name, {}
                    ).get(year_name, {}).get(semester_name, [])

                    if subject not in allowed_subjects:
                        skipped += 1
                        continue

                    # Check file size
                    if item.file_size > 20 * 1024 * 1024:
                        skipped += 1
                        continue

                    with archive.open(item) as source:
                        file_data = source.read(
                            20 * 1024 * 1024 + 1
                        )

                    if len(file_data) > 20 * 1024 * 1024:
                        skipped += 1
                        continue

                    # Validate PDF
                    if not file_data.startswith(b"%PDF-"):
                        skipped += 1
                        continue

                    # Check duplicate PDF
                    file_hash = hashlib.sha256(
                        file_data
                    ).hexdigest()

                    if file_hash in existing_hashes:
                        skipped += 1
                        continue

                    # Save PDF
                    filename = str(uuid.uuid4()) + ".pdf"

                    file_path = os.path.join(
                        UPLOAD_FOLDER,
                        filename
                    )

                    with open(file_path, "wb") as destination:
                        destination.write(file_data)

                    created_files.append(file_path)

                    # Save all details in database
                    cursor.execute("""
                        INSERT INTO materials
                        (
                            subject,
                            material_type,
                            filename,
                            department,
                            year,
                            semester
                        )
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        subject,
                        category.title(),
                        filename,
                        department_name,
                        year_name,
                        semester_name
                    ))

                    existing_hashes.add(file_hash)
                    uploaded += 1

                conn.commit()
                conn.close()
                conn = None

            return (
                f"Bulk upload completed! "
                f"{uploaded} PDFs uploaded, "
                f"{skipped} files skipped."
            )

        except Exception as error:

            if conn:
                conn.rollback()
                conn.close()

            for file_path in created_files:
                if os.path.exists(file_path):
                    os.remove(file_path)

            return "Bulk upload failed: " + str(error)

        finally:

            if os.path.exists(zip_path):
                os.remove(zip_path)

    return render_template("bulk_upload.html")

# ---------------- DOWNLOAD ----------------

@app.route("/uploads/<filename>")
def download(filename):

    if "student_id" not in session:
        return redirect(url_for("login"))

    return send_from_directory(
        UPLOAD_FOLDER,
        filename,
        as_attachment=True
    )


# ---------------- LOGOUT ----------------

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("home"))

#-----------------------------------------------------


@app.route("/get_subjects")
def get_subjects():

    department = request.args.get("department", "").strip()
    year = request.args.get("year", "").strip()
    semester = request.args.get("semester", "").strip()

    department = ALLOWED_DEPARTMENTS.get(
        department.lower(), department
    )

    year = ALLOWED_YEARS.get(
        year.lower(), year
    )

    semester = semester.title()

    subjects = DEPARTMENT_SUBJECTS.get(
        department, {}
    ).get(year, {}).get(semester, [])

    return jsonify({"subjects": subjects})


# ---------------- RUN APPLICATION ----------------

if __name__ == "__main__":

    app.run(debug=True)
