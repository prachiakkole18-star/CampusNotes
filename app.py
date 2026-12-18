import csv
import os
import uuid
import sqlite3
import zipfile
import hashlib
import requests
import secrets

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
    jsonify,
    flash
)
from functools import wraps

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
ADMIN_EMAIL = "admin@campusnotes.com"
ADMIN_PASSWORD = "campus@2026"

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

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS login_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL,
            login_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            ip_address TEXT,
            status TEXT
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

        if student and check_password_hash(student["password"], password):

            cursor.execute("""
                INSERT INTO login_history
                (email, ip_address, status)
                VALUES (?, ?, ?)
            """, (email, request.remote_addr, "Success"))

            conn.commit()
            conn.close()

            session["student_id"] = student["id"]
            session["student_name"] = student["name"]

            return redirect(url_for("confirm_login"))

        cursor.execute("""
            INSERT INTO login_history
            (email, ip_address, status)
            VALUES (?, ?, ?)
        """, (email, request.remote_addr, "Failed"))

        conn.commit()
        conn.close()

        return "Invalid email or password."

    return render_template("login.html")
#---------------------admin login-----------

@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if email == ADMIN_EMAIL.lower() and password == ADMIN_PASSWORD:

            session["is_admin"] = True
            return redirect(url_for("admin_history"))

        return "Invalid Admin Email or Password!"

    return render_template("admin_login.html")


def admin_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not session.get("is_admin"):
            return redirect(url_for("admin_login"))
        return function(*args, **kwargs)
    return wrapper


@app.route("/admin-history")
@admin_required
def admin_history():

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, email, login_time, ip_address, status
        FROM login_history
        ORDER BY id DESC
    """)

    history = cursor.fetchall()
    conn.close()

    return render_template(
        "admin_history.html",
        history=history
    )

@app.route("/delete-history/<int:history_id>", methods=["POST"])
@admin_required
def delete_history(history_id):

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM login_history WHERE id = ?",
        (history_id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("admin_history"))


@app.route("/delete-all-history", methods=["POST"])
@admin_required
def delete_all_history():

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM login_history")

    conn.commit()
    conn.close()

    return redirect(url_for("admin_history"))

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


# ---------------- ZIP BULK UPLOAD ----------------

@app.route("/bulk-upload", methods=["GET", "POST"])
def bulk_upload():

    if "student_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        zip_file = request.files.get("zipfile")

        if not zip_file or not zip_file.filename.lower().endswith(".zip"):
            return "Please upload a valid ZIP file."

        uploaded = 0
        skipped = 0
        saved_files = []

        try:
            with zipfile.ZipFile(zip_file) as z:

                conn = get_db()
                cursor = conn.cursor()

                try:
                    for file_info in z.infolist():

                        if file_info.is_dir():
                            continue

                        filename = file_info.filename.replace("\\", "/")
                        parts = filename.split("/")

                        # Expected: 7 parts
                        if len(parts) != 7:
                            skipped += 1
                            continue

                        parent, department, year, semester, subject, material_type, original_filename = parts

                        # Check parent folder
                        if parent != "bulk_materials":
                            skipped += 1
                            continue

                        # Prevent unsafe paths
                        if (
                            filename.startswith("/")
                            or ".." in parts
                            or not original_filename
                        ):
                            skipped += 1
                            continue

                        # Validate department
                        department_name = ALLOWED_DEPARTMENTS.get(
                            department.strip().lower()
                        )

                        if not department_name:
                            skipped += 1
                            continue

                        # Validate year
                        year_name = ALLOWED_YEARS.get(
                            year.strip().lower()
                        )

                        if not year_name:
                            skipped += 1
                            continue

                        # Validate semester
                        if semester not in DEPARTMENT_SUBJECTS.get(
                            department_name, {}
                        ).get(year_name, {}):
                            skipped += 1
                            continue

                        # Validate subject
                        allowed_subjects = DEPARTMENT_SUBJECTS[
                            department_name
                        ][year_name][semester]

                        if subject.strip() not in allowed_subjects:
                            skipped += 1
                            continue

                        # Validate material type
                        material_type = material_type.strip().lower()

                        if material_type not in ["notes", "pyqs"]:
                            skipped += 1
                            continue

                        material_type = material_type.title()

                        # Only PDF files
                        if not original_filename.lower().endswith(".pdf"):
                            skipped += 1
                            continue

                        # Check file size
                        if file_info.file_size > 110 * 1024 * 1024:
                            skipped += 1
                            continue

                        # Read PDF
                        with z.open(file_info) as source:
                            file_data = source.read(
                                110 * 1024 * 1024 + 1
                            )

                        if not file_data.startswith(b"%PDF-"):
                            skipped += 1
                            continue

                        if len(file_data) > 110 * 1024 * 1024:
                            skipped += 1
                            continue

                        # Generate unique filename
                        unique_name = str(uuid.uuid4()) + ".pdf"

                        save_path = os.path.join(
                            UPLOAD_FOLDER,
                            unique_name
                        )

                        # Save PDF
                        with open(save_path, "wb") as destination:
                            destination.write(file_data)

                        saved_files.append(save_path)

                        # Insert into database
                        cursor.execute("""
                            INSERT INTO materials
                            (subject, material_type, filename,
                             department, year, semester)
                            VALUES (?, ?, ?, ?, ?, ?)
                        """, (
                            subject.strip(),
                            material_type,
                            unique_name,
                            department_name,
                            year_name,
                            semester
                        ))

                        uploaded += 1

                    conn.commit()

                except Exception:
                    conn.rollback()

                    for path in saved_files:
                        if os.path.exists(path):
                            os.remove(path)

                    raise

                finally:
                    conn.close()

            return (
                f"Bulk upload completed! "
                f"Uploaded: {uploaded}, Skipped: {skipped}"
            )

        except zipfile.BadZipFile:
            return "Invalid or corrupted ZIP file."

        except Exception as e:
            return f"Upload error: {str(e)}"

    return render_template("bulk_upload.html")

#-------------------------------------------------

@app.route("/upload", methods=["GET", "POST"])
def upload():

    if "student_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        department = request.form.get("department", "").strip()
        year = request.form.get("year", "").strip()
        semester = request.form.get("semester", "").strip()
        subject = request.form.get("subject", "").strip()
        material_type = request.form.get("material_type", "").strip()
        file = request.files.get("file")

        department_name = ALLOWED_DEPARTMENTS.get(department.lower())
        year_name = ALLOWED_YEARS.get(year.lower())

        if not department_name or not year_name:
            flash("Invalid department or year.")
            return redirect(url_for("upload"))

        allowed_subjects = DEPARTMENT_SUBJECTS.get(
            department_name, {}
        ).get(year_name, {}).get(semester, [])

        if subject not in allowed_subjects:
            flash("Invalid subject or semester.")
            return redirect(url_for("upload"))

        if material_type not in ["Notes", "PYQs"]:
            flash("Invalid material type.")
            return redirect(url_for("upload"))

        if not file or not file.filename.lower().endswith(".pdf"):
            flash("Please select a valid PDF file.")
            return redirect(url_for("upload"))

        file_data = file.read(110 * 1024 * 1024 + 1)

        if not file_data.startswith(b"%PDF-") or len(file_data) > 110 * 1024 * 1024:
            flash("Invalid PDF or file exceeds 110 MB.")
            return redirect(url_for("upload"))

        unique_name = str(uuid.uuid4()) + ".pdf"

        save_path = os.path.join(UPLOAD_FOLDER, unique_name)

        try:
            with open(save_path, "wb") as destination:
                destination.write(file_data)

            conn = get_db()
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO materials
                (subject, material_type, filename,
                 department, year, semester)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                subject,
                material_type,
                unique_name,
                department_name,
                year_name,
                semester
            ))

            conn.commit()
            conn.close()

            flash("Material uploaded successfully!")
            return redirect(url_for("upload"))

        except Exception as e:
            if os.path.exists(save_path):
                os.remove(save_path)

            try:
                conn.close()
            except:
                pass

            flash("Upload failed: " + str(e))
            return redirect(url_for("upload"))

    return render_template("upload.html")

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




@app.route("/get_semesters")
def get_semesters():

    department = request.args.get("department", "").strip()
    year = request.args.get("year", "").strip()

    department_name = next(
        (d for d in DEPARTMENT_SUBJECTS
         if d.lower() == department.lower()),
        None
    )

    if not department_name:
        return jsonify({"semesters": []})

    year_name = next(
        (y for y in DEPARTMENT_SUBJECTS[department_name]
         if y.lower() == year.lower()),
        None
    )

    if not year_name:
        return jsonify({"semesters": []})

    semesters = list(
        DEPARTMENT_SUBJECTS[department_name][year_name].keys()
    )

    return jsonify({"semesters": semesters})


@app.route("/get_subjects")
def get_subjects():

    department = request.args.get("department", "").strip()
    year = request.args.get("year", "").strip()
    semester = request.args.get("semester", "").strip()

    department_name = next(
        (d for d in DEPARTMENT_SUBJECTS
         if d.lower() == department.lower()),
        None
    )

    if not department_name:
        return jsonify({"subjects": []})

    year_name = next(
        (y for y in DEPARTMENT_SUBJECTS[department_name]
         if y.lower() == year.lower()),
        None
    )

    if not year_name:
        return jsonify({"subjects": []})

    semester_name = next(
        (s for s in DEPARTMENT_SUBJECTS[department_name][year_name]
         if s.lower() == semester.lower()),
        None
    )

    if not semester_name:
        return jsonify({"subjects": []})

    subjects = DEPARTMENT_SUBJECTS[
        department_name
    ][year_name][semester_name]

    return jsonify({"subjects": subjects})



# ---------------- RUN APPLICATION ----------------

if __name__ == "__main__":

    app.run(debug=True)
