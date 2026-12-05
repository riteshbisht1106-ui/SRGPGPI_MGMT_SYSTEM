from flask import Flask, render_template
from sqlalchemy import text
from config import Config
from extensions import db

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/dbtest")
def dbtest():
    db.session.execute(text("SELECT 1"))
    return "Database connected!"

if __name__ == "__main__":
    app.run(debug=True)