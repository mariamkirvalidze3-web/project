import json
import os
import uuid
from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "dev-secret-change-in-production"

FILE = "profiles.json"
UPLOAD_FOLDER = os.path.join("static", "uploads")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# ---------- Data Helpers (shared with Luka & Salome) ----------

def load_profiles():
    try:
        with open(FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_profiles(profiles):
    with open(FILE, "w", encoding="utf-8") as f:
        json.dump(profiles, f, indent=4, ensure_ascii=False)


def parse_csv_list(raw):
    """Turn 'English, Public Speaking' into ['English', 'Public Speaking']."""
    return [item.strip() for item in raw.split(",") if item.strip()]


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def get_current_user_id():
    return session.get("user_id")


def search_profiles(query="", mode="learn", level="", language=""):
    """
    Helper for Luka's Home & Search Results pages.
    - mode="learn": user wants to learn `query`, so match profiles that TEACH it.
    - mode="teach": user wants to teach `query`, so match profiles that want to LEARN it.
    """
    profiles = load_profiles()
    q = query.strip().lower()
    lvl = level.strip().lower()
    lang = language.strip().lower()
    results = []

    for p in profiles.values():
        if lvl and p.get("experience_level", "").lower() != lvl:
            continue
        if lang and not any(lang in l.lower() for l in p.get("languages", [])):
            continue

        if q:
            target_field = "teach" if mode == "learn" else "learn"
            if not any(q in skill.lower() for skill in p.get(target_field, [])):
                continue

        results.append(p)

    return results


def build_profile_from_form(user_id, existing=None):
    existing = existing or {}
    photo_filename = existing.get("photo", "")

    photo = request.files.get("photo")
    if photo and photo.filename and allowed_file(photo.filename):
        ext = photo.filename.rsplit(".", 1)[1].lower()
        filename = secure_filename(f"{user_id}.{ext}")
        photo.save(os.path.join(UPLOAD_FOLDER, filename))
        photo_filename = f"uploads/{filename}"

    return {
        "id": user_id,
        "name": request.form.get("name", "").strip(),
        "bio": request.form.get("bio", "").strip(),
        "teach": parse_csv_list(request.form.get("teach", "")),
        "learn": parse_csv_list(request.form.get("learn", "")),
        "languages": parse_csv_list(request.form.get("languages", "")),
        "experience_level": request.form.get("experience_level", "Beginner").strip(),
        "photo": photo_filename,
    }


# ---------- MARIAM'S PART: Profile Routes ----------

@app.route("/create-profile", methods=["GET", "POST"])
def create_profile():
    # Salome's /sign-up should set session["user_id"] and redirect here.
    # Fallback ID allows standalone testing before sign-up is connected.
    user_id = get_current_user_id() or str(uuid.uuid4())[:8]

    if request.method == "POST":
        profiles = load_profiles()
        profiles[user_id] = build_profile_from_form(user_id)
        save_profiles(profiles)
        session["user_id"] = user_id
        return redirect(url_for("home"))

    return render_template("profile_form.html", mode="create", profile={})


@app.route("/profile")
def my_profile():
    user_id = get_current_user_id()
    profiles = load_profiles()

    if not user_id or user_id not in profiles:
        return redirect(url_for("create_profile"))

    return render_template("profile.html", profile=profiles[user_id], is_owner=True)


@app.route("/edit-profile", methods=["GET", "POST"])
def edit_profile():
    user_id = get_current_user_id()
    profiles = load_profiles()

    if not user_id or user_id not in profiles:
        return redirect(url_for("create_profile"))

    if request.method == "POST":
        profiles[user_id] = build_profile_from_form(user_id, existing=profiles[user_id])
        save_profiles(profiles)
        return redirect(url_for("my_profile"))

    return render_template("profile_form.html", mode="edit", profile=profiles[user_id])


@app.route("/profile/<user_id>")
def view_profile(user_id):
    profiles = load_profiles()
    profile = profiles.get(user_id)
    if not profile:
        return "Profile not found", 404

    is_owner = (user_id == get_current_user_id())
    return render_template("profile.html", profile=profile, is_owner=is_owner)


# ---------- TEAMMATES' PLACEHOLDERS (Replace when ready) ----------

@app.route("/")
def home():
    return render_template("home.html")


@app.route("/search")
def search():
    query = request.args.get("q", "")
    mode = request.args.get("mode", "learn")
    level = request.args.get("level", "")
    language = request.args.get("language", "")
    results = search_profiles(query=query, mode=mode, level=level, language=language)
    return render_template(
        "search.html",
        query=query,
        mode=mode,
        level=level,
        language=language,
        results=results,
    )


@app.route("/sign-in")
def sign_in():
    return render_template("sign_in.html")


@app.route("/sign-up")
def sign_up():
    return redirect(url_for("create_profile"))


if __name__ == "__main__":
    app.run(debug=True)
