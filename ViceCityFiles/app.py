"""Vice City Files - IS211 blogging application."""
import os
import secrets
import sqlite3
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path

import bleach
from flask import (
    Flask, abort, flash, g, redirect, render_template, request,
    session, url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = Path(__file__).resolve().parent
app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config["DATABASE"] = os.environ.get("BLOG_DATABASE", str(BASE_DIR / "blog.db"))
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"


# Connect to SQLite.
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def today():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def init_db():
    """Set up the database and add starter posts if needed."""
    db = get_db()
    db.executescript((BASE_DIR / "schema.sql").read_text(encoding="utf-8"))
    if db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        # Sample accounts for testing the login.
        db.executemany(
            "INSERT INTO users (username, password_hash, display_name) VALUES (?, ?, ?)",
            [
                ("admin", generate_password_hash("vicecity123"), "Alex"),
                ("writer", generate_password_hash("writer123"), "Jordan"),
            ],
        )
        db.executemany("INSERT INTO categories (name) VALUES (?)",
                       [("World & Setting",), ("Wishlist",), ("Community",)])
        db.executemany(
            """INSERT INTO posts (title, content, published_date, author_id,
                                  category_id, published)
               VALUES (?, ?, ?, ?, ?, ?)""",
            [
                ("Things I hope we can do in GTA VI",
                 "<p>I'm just as excited to explore the map as I am to play through the story. I hope there are more buildings we can actually go inside, like stores, restaurants, and random houses.</p><p>It would also be cool if there were more things to do when you're not on a mission. Sometimes I just want to drive around, listen to the radio, and see what I can find. Nothing on this list is confirmed; it's just a wishlist.</p>",
                 "2026-12-18 12:00:00", 1, 2, 1),
                ("I hope Vice City has a lot to explore",
                 "<p>I'm curious to see how different the city feels during the day versus at night. The beaches, neighborhoods, and smaller areas outside the city are probably what I'm most interested in exploring.</p><p>I don't necessarily need the map to be huge. I'd rather have smaller areas with actual things to discover than spend half the game driving through empty space.</p>",
                 "2026-12-16 12:00:00", 1, 1, 1),
                ("My plan for playing GTA VI",
                 "<p>I'm trying to avoid spoilers, which is probably going to be impossible once the game comes out. I want to go in without looking up every collectible or watching someone else finish the story first.</p><p>I'll probably spend a lot of time exploring before I even get that far into the main missions. I like finding little things on my own instead of following a guide the whole time.</p>",
                 "2026-12-14 12:00:00", 2, 3, 1),
                ("Things to try on my first playthrough",
                 "<p>Still working on this post. Make a list of things to try before starting the main story.</p>",
                 None, 1, 2, 0),
            ],
        )
    db.commit()


# Get the logged-in user from the session.
@app.before_request
def load_user():
    g.user = None
    if "user_id" in session:
        g.user = get_db().execute(
            "SELECT id, username, display_name FROM users WHERE id = ?",
            (session["user_id"],),
        ).fetchone()
    # Check the security token on submitted forms.
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)
    if request.method == "POST":
        if not secrets.compare_digest(session["csrf_token"], request.form.get("csrf_token", "")):
            abort(400, "Invalid form token. Reload the page and try again.")


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.user is None:
            flash("Please log in first.")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped_view


POST_QUERY = """
    SELECT posts.*, users.display_name AS author, categories.name AS category
    FROM posts
    JOIN users ON posts.author_id = users.id
    LEFT JOIN categories ON posts.category_id = categories.id
"""


def get_categories():
    return get_db().execute("SELECT * FROM categories ORDER BY name").fetchall()


@app.route("/")
def index():
    posts = get_db().execute(
        POST_QUERY + " WHERE published = 1 ORDER BY published_date DESC, posts.id DESC"
    ).fetchall()
    return render_template("index.html", posts=posts, categories=get_categories(), category=None)


@app.route("/category/<int:category_id>")
def category_posts(category_id):
    db = get_db()
    category = db.execute("SELECT * FROM categories WHERE id = ?", (category_id,)).fetchone()
    if category is None:
        abort(404)
    posts = db.execute(
        POST_QUERY + " WHERE published = 1 AND category_id = ? ORDER BY published_date DESC, posts.id DESC",
        (category_id,),
    ).fetchall()
    return render_template("index.html", posts=posts, categories=get_categories(), category=category)


@app.route("/post/<int:post_id>")
def post_detail(post_id):
    post = get_db().execute(POST_QUERY + " WHERE posts.id = ? AND published = 1", (post_id,)).fetchone()
    if post is None:
        abort(404)
    return render_template("post.html", post=post)


@app.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = get_db().execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            return redirect(url_for("dashboard"))
        flash("Incorrect username or password.")
    return render_template("login.html")


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/dashboard")
@login_required
def dashboard():
    posts = get_db().execute(
        POST_QUERY + " WHERE author_id = ? ORDER BY posts.id DESC", (g.user["id"],)
    ).fetchall()
    return render_template("dashboard.html", posts=posts, categories=get_categories())


# Make sure this post belongs to the logged-in user.
def own_post(post_id):
    post = get_db().execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
    if post is None:
        abort(404)
    if post["author_id"] != g.user["id"]:
        abort(403)
    return post


def read_post_form():
    """Read the form and clean the HTML before saving."""
    title = request.form.get("title", "").strip()
    content = request.form.get("content", "").strip()
    category_id = request.form.get("category_id", "")
    if not title or len(title) > 160 or not content:
        raise ValueError("Enter a title (up to 160 characters) and content.")
    if category_id:
        if not get_db().execute("SELECT id FROM categories WHERE id = ?", (category_id,)).fetchone():
            raise ValueError("Choose a valid category.")
    else:
        category_id = None
    content = bleach.clean(content, tags=["p", "br", "h2", "h3", "strong", "em", "b", "i",
        "ul", "ol", "li", "blockquote", "a"], attributes={"a": ["href", "title"]}, strip=True)
    return title, content, category_id


@app.route("/add", methods=["GET", "POST"])
@login_required
def add_post():
    if request.method == "POST":
        try:
            title, content, category_id = read_post_form()
            published = int(request.form.get("published") == "1")
            db = get_db()
            db.execute(
                """INSERT INTO posts (title, content, published_date, author_id, category_id, published)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (title, content, today() if published else None, g.user["id"], category_id, published),
            )
            db.commit()
            flash("Post created.")
            return redirect(url_for("dashboard"))
        except ValueError as error:
            flash(str(error))
    return render_template("editor.html", post=None, categories=get_categories())


@app.route("/edit/<int:post_id>", methods=["GET", "POST"])
@login_required
def edit_post(post_id):
    post = own_post(post_id)
    if request.method == "POST":
        try:
            title, content, category_id = read_post_form()
            db = get_db()
            db.execute("UPDATE posts SET title = ?, content = ?, category_id = ? WHERE id = ?",
                       (title, content, category_id, post_id))
            db.commit()
            flash("Post updated.")
            return redirect(url_for("dashboard"))
        except ValueError as error:
            flash(str(error))
    return render_template("editor.html", post=post, categories=get_categories())


@app.route("/delete/<int:post_id>", methods=["POST"])
@login_required
def delete_post(post_id):
    own_post(post_id)
    db = get_db()
    db.execute("DELETE FROM posts WHERE id = ?", (post_id,))
    db.commit()
    flash("Post deleted.")
    return redirect(url_for("dashboard"))


@app.route("/unpublish/<int:post_id>", methods=["POST"])
@login_required
def unpublish_post(post_id):
    own_post(post_id)
    db = get_db()
    db.execute("UPDATE posts SET published = 0 WHERE id = ?", (post_id,))
    db.commit()
    flash("Post unpublished. It is still in your dashboard.")
    return redirect(url_for("dashboard"))


@app.route("/publish/<int:post_id>", methods=["POST"])
@login_required
def publish_post(post_id):
    own_post(post_id)
    db = get_db()
    db.execute("""UPDATE posts SET published = 1,
                  published_date = COALESCE(published_date, ?) WHERE id = ?""",
               (today(), post_id))
    db.commit()
    flash("Post published.")
    return redirect(url_for("dashboard"))


@app.route("/categories", methods=["POST"])
@login_required
def add_category():
    name = request.form.get("name", "").strip()
    if not name or len(name) > 60:
        flash("Enter a category name up to 60 characters.")
    else:
        db = get_db()
        try:
            db.execute("INSERT INTO categories (name) VALUES (?)", (name,))
            db.commit()
            flash("Category added.")
        except sqlite3.IntegrityError:
            flash("That category already exists.")
    return redirect(url_for("dashboard"))


@app.template_filter("date_label")
def date_label(value):
    return datetime.strptime(value, "%Y-%m-%d %H:%M:%S").strftime("%b %d, %Y") if value else "Not published"


@app.errorhandler(404)
@app.errorhandler(403)
@app.errorhandler(400)
def error_page(error):
    return render_template("error.html", error=error), error.code


# Set up the database before starting Flask.
with app.app_context():
    init_db()

if __name__ == "__main__":
    app.run()
