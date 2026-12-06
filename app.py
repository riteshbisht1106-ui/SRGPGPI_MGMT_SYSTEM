import io
from datetime import datetime, timedelta

import qrcode
from flask import (Flask, render_template, request, redirect, session,
                   flash, send_file)
from sqlalchemy.exc import IntegrityError

from config import Config
from extensions import db
from auth import login_required, admin_required
from models.student import Student
from models.user import User
from models.subject import Subject
from models.lecture_session import LectureSession
from models.attendance import Attendance

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

with app.app_context():
    db.create_all()


# ---------- helpers ----------

def current_user():
    uid = session.get("user_id")
    return db.session.get(User, uid) if uid else None


@app.context_processor
def inject_user():
    return {"me": current_user()}


def attend_url(token):
    base = app.config["BASE_URL"].rstrip("/") or request.host_url.rstrip("/")
    return f"{base}/attend/{token}"


@app.errorhandler(403)
def forbidden(e):
    return render_template("message.html", text="Access denied: ye page sirf admin ke liye hai."), 403


# ---------- public + auth ----------

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    next_url = request.args.get("next") or request.form.get("next") or "/dashboard"
    if not next_url.startswith("/") or next_url.startswith("//"):
        next_url = "/dashboard"

    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            session.clear()
            session["user_id"] = user.id
            session["role"] = user.role
            return redirect(next_url)

        error = "Galat username ya password"

    return render_template("login.html", error=error, next_url=next_url)


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


# ---------- dashboard ----------

@app.route("/dashboard")
@login_required
def dashboard():
    user = current_user()
    if not user:
        session.clear()
        return redirect("/login")

    if user.role == "admin":
        subjects = Subject.query.order_by(Subject.name).all()
        return render_template(
            "dashboard.html", user=user, subjects=subjects,
            default_minutes=app.config["QR_VALID_MINUTES"],
        )

    student = Student.query.filter_by(roll_number=user.username).first()
    records = []
    if student:
        records = (Attendance.query.filter_by(student_id=student.id)
                   .order_by(Attendance.marked_at.desc()).all())
    return render_template("dashboard.html", user=user, student=student, records=records)


# ---------- students (admin) ----------

@app.route("/students", methods=["GET", "POST"])
@admin_required
def students():
    if request.method == "POST":
        roll = request.form["roll_number"].strip()
        name = request.form["name"].strip()
        password = request.form["password"]

        if not roll or not name or len(password) < 6:
            flash("Sab fields bharo. Password kam se kam 6 character ka ho.", "error")
        else:
            try:
                db.session.add(Student(roll_number=roll, name=name))
                user = User(username=roll, role="student")
                user.set_password(password)
                db.session.add(user)
                db.session.commit()
                flash(f"{name} add ho gaya.", "success")
            except IntegrityError:
                db.session.rollback()
                flash("Ye roll number pehle se hai!", "error")
        return redirect("/students")

    all_students = Student.query.order_by(Student.roll_number).all()
    return render_template("students.html", students=all_students)


# ---------- subjects (admin) ----------

@app.route("/subjects", methods=["GET", "POST"])
@admin_required
def subjects():
    if request.method == "POST":
        name = request.form["name"].strip()
        if not name:
            flash("Subject ka naam likho.", "error")
        else:
            try:
                db.session.add(Subject(name=name))
                db.session.commit()
                flash(f"Subject '{name}' add ho gaya.", "success")
            except IntegrityError:
                db.session.rollback()
                flash("Ye subject pehle se hai!", "error")
        return redirect("/subjects")

    all_subjects = Subject.query.order_by(Subject.name).all()
    return render_template("subjects.html", subjects=all_subjects)


# ---------- lecture + QR (admin) ----------

@app.route("/lecture/new", methods=["POST"])
@admin_required
def lecture_new():
    subject_id = request.form.get("subject_id", type=int)
    minutes = request.form.get("minutes", default=app.config["QR_VALID_MINUTES"], type=int)
    subject = db.session.get(Subject, subject_id) if subject_id else None

    if not subject:
        flash("Pehle subject chuno (subject na ho to Subjects page pe banao).", "error")
        return redirect("/dashboard")

    minutes = max(1, min(minutes, 120))
    lec = LectureSession(
        subject_id=subject.id,
        expires_at=datetime.now() + timedelta(minutes=minutes),
    )
    db.session.add(lec)
    db.session.commit()
    return redirect(f"/lecture/{lec.id}")


@app.route("/lecture/<int:lecture_id>")
@admin_required
def lecture(lecture_id):
    lec = db.get_or_404(LectureSession, lecture_id)
    records = (Attendance.query.filter_by(lecture_id=lec.id)
               .order_by(Attendance.marked_at).all())
    return render_template(
        "lecture.html", lec=lec, records=records, url=attend_url(lec.token),
    )


@app.route("/qr/<token>.png")
@admin_required
def qr_image(token):
    lec = LectureSession.query.filter_by(token=token).first_or_404()
    img = qrcode.make(attend_url(lec.token))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return send_file(buf, mimetype="image/png")


# ---------- QR scan = attendance ----------

@app.route("/attend/<token>")
@login_required
def attend(token):
    user = current_user()
    if not user:
        session.clear()
        return redirect("/login")

    lec = LectureSession.query.filter_by(token=token).first()
    if not lec:
        flash("Ye QR code galat hai.", "error")
        return redirect("/dashboard")

    if user.role != "student":
        flash("Sirf students attendance laga sakte hain.", "error")
        return redirect("/dashboard")

    if lec.is_expired():
        flash("Ye QR expire ho chuka hai. Teacher se naya QR maango.", "error")
        return redirect("/dashboard")

    student = Student.query.filter_by(roll_number=user.username).first()
    if not student:
        flash("Tumhara student record nahi mila. Admin se baat karo.", "error")
        return redirect("/dashboard")

    try:
        db.session.add(Attendance(lecture_id=lec.id, student_id=student.id))
        db.session.commit()
        flash(f"{lec.subject.name} ki attendance lag gayi!", "success")
    except IntegrityError:
        db.session.rollback()
        flash("Is lecture ki attendance pehle se lagi hui hai.", "info")

    return redirect("/dashboard")


# ---------- attendance records (admin) ----------

@app.route("/attendance")
@admin_required
def attendance():
    subject_id = request.args.get("subject_id", type=int)
    q = Attendance.query.join(LectureSession)
    if subject_id:
        q = q.filter(LectureSession.subject_id == subject_id)
    records = q.order_by(Attendance.marked_at.desc()).all()
    all_subjects = Subject.query.order_by(Subject.name).all()
    return render_template(
        "attendance.html", records=records, subjects=all_subjects,
        selected=subject_id,
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=True)