"""Small end-to-end tests using a temporary SQLite database."""
import tempfile
import unittest
from pathlib import Path
from app import app, init_db, get_db


class BlogTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.original_database = app.config["DATABASE"]
        app.config.update(TESTING=True, DATABASE=str(Path(self.temp.name) / "test.db"))
        with app.app_context():
            init_db()
        self.client = app.test_client()

    def tearDown(self):
        app.config["DATABASE"] = self.original_database
        self.temp.cleanup()

    def post(self, path, **data):
        # GET initializes a session token, then POST supplies it like the forms.
        self.client.get("/")
        with self.client.session_transaction() as session:
            data["csrf_token"] = session["csrf_token"]
        return self.client.post(path, data=data, follow_redirects=True)

    def login(self, username="admin", password="vicecity123"):
        return self.post("/login", username=username, password=password)

    def test_home_sorting_categories_and_permalinks(self):
        page = self.client.get("/").get_data(as_text=True)
        self.assertLess(page.index("Things I hope"), page.index("I hope Vice City"))
        self.assertLess(page.index("I hope Vice City"), page.index("My plan for playing"))
        self.assertNotIn("Things to try on my first playthrough", page)
        self.assertIn("Permalink: /post/1", page)
        self.assertEqual(self.client.get("/post/1").status_code, 200)
        self.assertEqual(self.client.get("/post/4").status_code, 404)
        filtered = self.client.get("/category/2").get_data(as_text=True)
        self.assertIn("Things I hope", filtered)
        self.assertNotIn("My plan for playing", filtered)

    def test_login_and_author_permissions(self):
        self.assertEqual(self.client.get("/dashboard").status_code, 302)
        self.assertIn(b"Incorrect username or password", self.login(password="wrong").data)
        page = self.login("writer", "writer123")
        self.assertIn(b"My plan for playing", page.data)
        self.assertNotIn(b"Things I hope", page.data)
        self.assertEqual(self.client.get("/edit/1").status_code, 403)
        self.assertEqual(self.post("/delete/1").status_code, 403)
        self.assertEqual(self.post("/unpublish/1").status_code, 403)
        self.post("/logout")
        self.assertEqual(self.client.get("/dashboard").status_code, 302)

    def test_create_edit_unpublish_republish_delete(self):
        self.login()
        self.assertIn(b"Category added", self.post("/categories", name="Music").data)
        with app.app_context():
            category_id = get_db().execute("SELECT id FROM categories WHERE name='Music'").fetchone()[0]
        self.assertIn(b"Music", self.client.get("/add").data)
        response = self.post("/add", title="Test drive", content="<p>Hello <strong>world</strong></p>",
                             category_id=str(category_id), published="1")
        self.assertIn(b"Post created", response.data)
        with app.app_context():
            post_id = get_db().execute("SELECT id FROM posts WHERE title='Test drive'").fetchone()[0]
        self.assertIn(b"Test drive", self.client.get("/").data)
        self.assertIn(b"Test drive", self.client.get(f"/category/{category_id}").data)
        self.assertEqual(self.client.get(f"/edit/{post_id}").status_code, 200)
        self.post(f"/edit/{post_id}", title="Updated drive", content='<p onclick="bad()">Edited</p><script>bad()</script>',
                  category_id=str(category_id))
        article = self.client.get(f"/post/{post_id}").data
        self.assertIn(b"Updated drive", article)
        self.assertNotIn(b"onclick=", article)
        self.assertNotIn(b"<script>", article)
        self.post(f"/unpublish/{post_id}")
        self.assertNotIn(b"Updated drive", self.client.get("/").data)
        self.assertEqual(self.client.get(f"/post/{post_id}").status_code, 404)
        self.assertIn(b"Updated drive", self.client.get("/dashboard").data)
        self.post(f"/publish/{post_id}")
        self.assertEqual(self.client.get(f"/post/{post_id}").status_code, 200)
        self.post(f"/delete/{post_id}")
        self.assertEqual(self.client.get(f"/post/{post_id}").status_code, 404)
        with app.app_context():
            self.assertIsNone(get_db().execute("SELECT id FROM posts WHERE id=?", (post_id,)).fetchone())

    def test_save_draft_and_validation(self):
        self.login()
        self.assertIn(b"Enter a title", self.post("/add", title="", content="x").data)
        self.assertIn(b"Choose a valid category", self.post("/add", title="Valid", content="x", category_id="999").data)
        self.post("/add", title="My private draft", content="Draft", category_id="")
        self.assertIn(b"My private draft", self.client.get("/dashboard").data)
        self.assertNotIn(b"My private draft", self.client.get("/").data)
        self.assertEqual(self.client.post("/categories", data={"name": "No token"}).status_code, 400)


if __name__ == "__main__":
    unittest.main()
