from collections import defaultdict
from datetime import datetime, time
from functools import wraps

from flask import Blueprint, flash, jsonify, redirect, render_template, request, session, url_for
from sqlalchemy import func
from werkzeug.security import check_password_hash, generate_password_hash

from .models import FocusSession, Task, User, db


main = Blueprint("main", __name__)


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("main.login"))
        return view(*args, **kwargs)

    return wrapped_view


def current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    return User.query.get(user_id)


def format_duration(total_seconds: int) -> str:
    hours, remainder = divmod(int(total_seconds), 3600)
    minutes, seconds = divmod(remainder, 60)
    if hours:
        return f"{hours}h {minutes}m {seconds}s"
    if minutes:
        return f"{minutes}m {seconds}s"
    return f"{seconds}s"


@main.route("/")
def index():
    if session.get("user_id"):
        return redirect(url_for("main.dashboard"))
    return redirect(url_for("main.login"))


@main.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("All fields are required.", "error")
            return render_template("register.html")

        existing = User.query.filter_by(email=email).first()
        if existing:
            flash("Email is already registered.", "error")
            return render_template("register.html")

        user = User(name=name, email=email, password_hash=generate_password_hash(password))
        db.session.add(user)
        db.session.commit()

        session["user_id"] = user.id
        flash("Welcome to FocusAtom!", "success")
        return redirect(url_for("main.dashboard"))

    return render_template("register.html")


@main.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()
        if not user or not check_password_hash(user.password_hash, password):
            flash("Invalid email or password.", "error")
            return render_template("login.html")

        session["user_id"] = user.id
        flash("Logged in successfully.", "success")
        return redirect(url_for("main.dashboard"))

    return render_template("login.html")


@main.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("main.login"))


@main.route("/dashboard")
@login_required
def dashboard():
    user = current_user()
    tasks = Task.query.filter_by(user_id=user.id).order_by(Task.created_at.desc()).all()

    active_session = FocusSession.query.filter_by(user_id=user.id, end_time=None).first()

    now_utc = datetime.utcnow()
    today_start = datetime.combine(now_utc.date(), time.min)
    today_sessions = FocusSession.query.filter(
        FocusSession.user_id == user.id,
        FocusSession.start_time >= today_start,
        FocusSession.end_time.isnot(None),
    ).all()

    todays_total_seconds = sum(item.duration or 0 for item in today_sessions)
    sessions_today = len(today_sessions)
    longest_session_seconds = max((item.duration or 0 for item in today_sessions), default=0)

    global_focus_count = FocusSession.query.filter(FocusSession.end_time.is_(None)).count()

    return render_template(
        "dashboard.html",
        user=user,
        tasks=tasks,
        active_session=active_session,
        todays_total_seconds=todays_total_seconds,
        sessions_today=sessions_today,
        longest_session_seconds=longest_session_seconds,
        global_focus_count=global_focus_count,
        format_duration=format_duration,
    )


@main.route("/tasks", methods=["POST"])
@login_required
def create_task():
    user = current_user()
    task_name = request.form.get("task_name", "").strip()
    if not task_name:
        flash("Task name cannot be empty.", "error")
        return redirect(url_for("main.dashboard"))

    task = Task(user_id=user.id, task_name=task_name)
    db.session.add(task)
    db.session.commit()
    flash("Task created.", "success")
    return redirect(url_for("main.dashboard"))


@main.route("/focus/start", methods=["POST"])
@login_required
def start_focus():
    user = current_user()
    task_id = request.form.get("task_id", type=int)

    if not task_id:
        flash("Please select a task.", "error")
        return redirect(url_for("main.dashboard"))

    task = Task.query.filter_by(id=task_id, user_id=user.id).first()
    if not task:
        flash("Selected task does not exist.", "error")
        return redirect(url_for("main.dashboard"))

    active = FocusSession.query.filter_by(user_id=user.id, end_time=None).first()
    if active:
        flash("You already have an active session.", "error")
        return redirect(url_for("main.focus_mode"))

    session_record = FocusSession(user_id=user.id, task_id=task.id)
    db.session.add(session_record)
    db.session.commit()

    return redirect(url_for("main.focus_mode"))


@main.route("/focus")
@login_required
def focus_mode():
    user = current_user()
    active_session = FocusSession.query.filter_by(user_id=user.id, end_time=None).first()

    if not active_session:
        flash("No active focus session found.", "error")
        return redirect(url_for("main.dashboard"))

    return render_template("focus_mode.html", active_session=active_session)


@main.route("/focus/stop", methods=["POST"])
@login_required
def stop_focus():
    user = current_user()
    active_session = FocusSession.query.filter_by(user_id=user.id, end_time=None).first()
    if not active_session:
        flash("No active session to stop.", "error")
        return redirect(url_for("main.dashboard"))

    end_time = datetime.utcnow()
    duration = int((end_time - active_session.start_time).total_seconds())

    rating_value = request.form.get("focus_rating", "").strip()
    focus_rating = int(rating_value) if rating_value.isdigit() else None

    active_session.end_time = end_time
    active_session.duration = max(duration, 0)
    active_session.focus_rating = focus_rating
    db.session.commit()

    flash("Focus session completed!", "success")
    return redirect(url_for("main.dashboard"))


@main.route("/history")
@login_required
def history():
    user = current_user()
    completed_sessions = (
        FocusSession.query.filter(
            FocusSession.user_id == user.id,
            FocusSession.end_time.isnot(None),
        )
        .order_by(FocusSession.start_time.desc())
        .all()
    )

    grouped = defaultdict(list)
    for item in completed_sessions:
        grouped[item.start_time.date()].append(item)

    daily_summary = []
    for day in sorted(grouped.keys(), reverse=True):
        items = grouped[day]
        total_seconds = sum(s.duration or 0 for s in items)
        longest_seconds = max((s.duration or 0 for s in items), default=0)
        daily_summary.append(
            {
                "date": day,
                "sessions": items,
                "total_seconds": total_seconds,
                "session_count": len(items),
                "longest_seconds": longest_seconds,
            }
        )

    return render_template("history.html", daily_summary=daily_summary, format_duration=format_duration)


@main.route("/api/global-focus")
@login_required
def global_focus_api():
    active_sessions = db.session.query(func.count(FocusSession.id)).filter(FocusSession.end_time.is_(None)).scalar()
    return jsonify({"active_focus_sessions": active_sessions})
