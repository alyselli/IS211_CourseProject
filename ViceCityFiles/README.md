# Vice City Files

IS211 Course Project - Option 2 (Blog Application)

Vice City Files is a small blog about GTA VI. It has posts about the game, things people hope to see in it, and general gaming discussions. Visitors can read posts without logging in. The newest posts appear at the top of the homepage.

The blog uses Python and Flask for the routes, SQLite to store the information, and HTML and CSS for the pages. When an author logs in, they can add, edit, delete, publish, or unpublish their own posts. They can also create categories and assign posts to them. Readers can click a category to see posts about that topic.

## How to run it on a Mac

Download and unzip the project. Open the project folder in VS Code and open a new terminal. Make sure the terminal is inside the folder containing app.py.

Run these commands:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Go to http://127.0.0.1:5000 in a browser.

The database (blog.db) is created automatically the first time the app runs. There is no need to create a database manually. Stop the app with Ctrl+C.

On Windows, create the environment with `py -m venv .venv` and activate it with `.venv\Scripts\Activate.ps1` before running the last two commands above.

## Login

There are two sample users so the multiple-user feature can be tested.

| Username | Password |
| --- | --- |
| admin | vicecity123 |
| writer | writer123 |

Each user can manage their own posts. These accounts are only meant for the classroom demo.

## Database

The database has three tables:

- **users:** Stores the user ID, username, password hash, and author name.
- **posts:** Stores the post ID, title, HTML content, published date, author ID, category ID, and publication status.
- **categories:** Stores a category ID and category name.

The author ID in the posts table connects a post to a user. The category ID connects a post to a category. A user can have multiple posts, and multiple posts can belong to the same category. A post does not have to have a category.

The published column is used to control which posts are visible on the homepage. A value of 1 means the post is published, and a value of 0 means it is not. Unpublishing a post changes this value without deleting the record. Passwords are stored as hashes rather than plain text.

## Main pages

| Page | What it does |
| --- | --- |
| / | Shows published posts, newest first |
| /login | Logs an author in |
| /dashboard | Shows the author's posts |
| /add | Creates a post |
| /edit/ID | Edits a post |
| /post/ID | Opens a single article |
| /category/ID | Shows posts in one category |

The dashboard also has buttons for deleting, publishing, and unpublishing posts.

## Extra credit

The app includes multiple users, a unique link for every post, the option to unpublish posts, and categories. One example of a permalink is /post/1. Categories can be made from the dashboard and chosen when adding or editing posts.

The app has not been deployed to PythonAnywhere. That is a separate optional extra-credit item.

## Testing the app

Log in as admin and try adding a post. Check the homepage to make sure the post appears. Go back to the dashboard to edit it, unpublish it, publish it again, and delete it. Try making a category and clicking the category link on the homepage. Finally, log out and sign in as writer to check that the two authors have separate dashboards.

There are also optional automated tests. Run `python -m unittest -v` to check the main features. They use a temporary test database.

## Upload to GitHub

Create an empty repository on GitHub called IS211_CourseProject. Open the terminal in this project folder and run:

```bash
git init
git add .
git commit -m "IS211 blog project"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/IS211_CourseProject.git
git push -u origin main
```

Replace YOUR-USERNAME with your GitHub username. Check that the repository contains app.py, schema.sql, requirements.txt, the templates and static folders, and this README. Submit the repository link to the professor.

The database file is not included in Git because the app creates it from schema.sql and the sample data in app.py when it starts.

## Notes

The starter articles are sample fan opinions, not confirmed gameplay information. The blog is not affiliated with Rockstar Games, and it does not use official game artwork. The sample account passwords and Flask development server are for local testing, not public hosting.
