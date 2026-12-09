# GameTrend

Website Link: https://the-revengers-gametrend-web-app-production.up.railway.app

GameTrend ranks the most popular games on each platform (PC, PlayStation, Xbox, and Nintendo Switch) based on votes from the gaming community. Users with accounts can vote once per week.

## Running It Locally

Required files: templates folder, static folder, .env.example, .gitignore, ProjectBe.py, account_db.py, account_routes.py, accounts_pages.py, run_with_accounts.py, README.md, database_setup.sql, requirements.txt

1. Install Python, MySQL Server, and MySQL Workbench.
2. Download or clone this GitHub repo.
3. Make sure MySQL Server is running.
4. Run database_setup.sql in MySQL Workbench. It creates the gamingtrends database and all of its tables.
5. Copy .env.example and rename the copy to .env.
6. Enter your MySQL username and password in .env.
7. In .env, set ACCOUNT_SECRET_KEY to a random key of at least 32 characters. To make one, run:
   python -c "import secrets; print(secrets.token_hex(32))"
8. Install dependencies:
   pip install -r requirements.txt
9. Start the application:
   python run_with_accounts.py
10. Open http://127.0.0.1:5000 and create an account to vote.

Press Ctrl + C in the terminal to stop the Flask server.

Note: Start the app with run_with_accounts.py, not ProjectBe.py. ProjectBe.py runs without user accounts, so nobody can log in or vote.