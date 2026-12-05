from flask import Flask, render_template
from sqlalchemy import text
from config import Config
from extensions import db
from models.student import Student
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
if __name__ == "__main__":
    app.run(debug=True)