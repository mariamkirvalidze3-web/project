from flask import Flask, render_template, request, redirect, url_for
import json

app = Flask(__name__)
FILE = "profile.json"

def load_profile():
    try:
        with open(FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except:
        return {}

@app.route("/")
def home():
    return render_template("home.html")

@app.route("/sign-in")
def sign_in():
    return render_template("sign_in.html")

@app.route("/sign-up")
def sign_up():
    return render_template("sign_up.html")

@app.route("/profile")
def profile():
    return render_template("profile.html", profile=load_profile())

@app.route("/edit-profile", methods=["GET", "POST"])
def edit_profile():
    if request.method == "POST":
        profile = {
            "name": request.form["name"],
            "bio": request.form["bio"],
            "teach": request.form["teach"],
            "learn": request.form["learn"]
        }
        with open(FILE, "w", encoding="utf-8") as file:
            json.dump(profile, file, indent=4)
        return redirect(url_for("profile"))
    return render_template("edit_profile.html", profile=load_profile())

@app.route("/other-profile")
def other_profile():
    return render_template("other_profile.html")

if __name__ == "__main__":
    app.run(debug=True)
