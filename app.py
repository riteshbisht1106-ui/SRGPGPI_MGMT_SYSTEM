from flask import Flask, render_template, request, redirect
from sqlalchemy import text
from config import Config
from extensions import db
from models.student import Student
from sqlalchemy.exc import IntegrityError
app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)
with app.app_context():
    db.create_all()
@app.route("/")
def home():
    return render_template("index.html")

@app.route("/dbtest")
def dbtest():
    db.session.execute(text("SELECT 1"))
    return "Database connected!"
@app.route("/addtest")
def addtest():
    s = Student(roll_number="101", name="Ritesh")
    db.session.add(s)
    db.session.commit()
    return "Student added!"
@app.route("/students")
def students():
    all_students = Student.query.all()
    result = ""
    for s in all_students:
        result += f"{s.id} - {s.roll_number} - {s.name}<br>"
    return result
@app.route("/add_student", methods=["GET", "POST"])
def add_student():
    error = None
    if request.method == "POST":
        roll = request.form["roll_number"].strip()
        name = request.form["name"].strip()

        try:
            s = Student(roll_number=roll, name=name)
            db.session.add(s)
            db.session.commit()
            return redirect("/students")
        except IntegrityError:
            db.session.rollback()
            error = "Ye roll number pehle se hai!"

    return render_template("add_student.html", error=error)
if __name__ == "__main__":
    app.run(debug=True)