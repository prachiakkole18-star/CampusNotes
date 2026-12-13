
import os
import uuid
import sqlite3
import zipfile
import hashlib
import requests

from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse, unquote

from flask import (
    Flask, render_template, request,
    send_from_directory, session,
    redirect, url_for
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)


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
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024


ALLOWED_DEPARTMENTS = {
    "cse": "CSE",
    "entc": "ENTC",
    "mechanical": "Mechanical",
    "civil": "Civil",
    "electrical": "Electrical"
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
            year TEXT
        )
    """)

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

    if "student_id" in session:
        return redirect(url_for("dashboard"))

    return render_template("index.html")


# ---------------- REGISTER ----------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        roll = request.form.get("roll", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not roll or not email or not password:
            return "Please fill all fields."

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

        if student and check_password_hash(
            student["password"], password
        ):

            session["student_id"] = student["id"]
            session["student_name"] = student["name"]

            return redirect(url_for("dashboard"))

        return "Invalid email or password."

    return render_template("login.html")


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

    materials = []

    if request.method == "POST":

        subject = request.form.get("subject", "").strip()
        material_type = request.form.get("material_type", "").strip()
        department = request.form.get("department", "").strip()
        year = request.form.get("year", "").strip()

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM materials
            WHERE subject = ?
            AND LOWER(TRIM(material_type)) = LOWER(TRIM(?))
            AND department = ?
            AND year = ?
            ORDER BY filename
        """, (
            subject,
            material_type,
            department,
            year
        ))

        materials = cursor.fetchall()

        conn.close()

    return render_template(
        "search.html",
        materials=materials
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

        file = request.files.get("file")

        if not subject or not material_type or not department or not year:
            return "Please fill all fields."

        if material_type.lower() not in ["notes", "pyqs"]:
            return "Invalid material type."

        if department.lower() not in ALLOWED_DEPARTMENTS:
            return "Invalid department."

        if year.lower() not in ALLOWED_YEARS:
            return "Invalid year."

        if not file or not file.filename:
            return "Please select a PDF file."

        if not file.filename.lower().endswith(".pdf"):
            return "Only PDF files are allowed."

        file_data = file.read()

        if not file_data.startswith(b"%PDF-"):
            return "The selected file is not a valid PDF."

        filename = str(uuid.uuid4()) + ".pdf"

        file_path = os.path.join(
            UPLOAD_FOLDER,
            filename
        )

        with open(file_path, "wb") as destination:
            destination.write(file_data)

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO materials
            (subject, material_type, filename, department, year)
            VALUES (?, ?, ?, ?, ?)
        """, (
            subject,
            material_type.title(),
            filename,
            ALLOWED_DEPARTMENTS[department.lower()],
            ALLOWED_YEARS[year.lower()]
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

                total_size = sum(
                    item.file_size for item in infos
                )

                if total_size > 100 * 1024 * 1024:
                    return "ZIP contents exceed the 100 MB limit."

                conn = get_db()
                cursor = conn.cursor()

                cursor.execute(
                    "SELECT filename FROM materials"
                )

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

                    if len(parts) != 5:
                        skipped += 1
                        continue

                    department = parts[0]
                    year = parts[1]
                    subject = parts[2]
                    category = parts[3].lower()

                    if category not in ["notes", "pyqs"]:
                        skipped += 1
                        continue

                    if department.lower() not in ALLOWED_DEPARTMENTS:
                        skipped += 1
                        continue

                    if year.lower() not in ALLOWED_YEARS:
                        skipped += 1
                        continue

                    if not subject.strip() or item.file_size > 20 * 1024 * 1024:
                        skipped += 1
                        continue

                    with archive.open(item) as source:

                        file_data = source.read(
                            20 * 1024 * 1024 + 1
                        )

                    if len(file_data) > 20 * 1024 * 1024:
                        skipped += 1
                        continue

                    if not file_data.startswith(b"%PDF-"):
                        skipped += 1
                        continue

                    file_hash = hashlib.sha256(
                        file_data
                    ).hexdigest()

                    if file_hash in existing_hashes:
                        skipped += 1
                        continue

                    filename = str(uuid.uuid4()) + ".pdf"

                    file_path = os.path.join(
                        UPLOAD_FOLDER,
                        filename
                    )

                    with open(file_path, "wb") as destination:
                        destination.write(file_data)

                    created_files.append(file_path)

                    cursor.execute("""
                        INSERT INTO materials
                        (subject, material_type, filename, department, year)
                        VALUES (?, ?, ?, ?, ?)
                    """, (
                        subject,
                        category.title(),
                        filename,
                        ALLOWED_DEPARTMENTS[department.lower()],
                        ALLOWED_YEARS[year.lower()]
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


# ---------------- RUN APPLICATION ----------------

if __name__ == "__main__":

    app.run(debug=True)
