# TrackFlow: Django Expense Tracker

Features: sign up / log in, per-user data, add/edit/delete expenses, category chips with emoji and colour,
search and filters (text, category, date range), grouped expense list, CSV export, dashboard with
spending ring, 6-month trend and recent activity. Responsive with a mobile bottom bar.

## Run
```
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py makemigrations tracker
python manage.py migrate
python manage.py runserver
```
Open http://127.0.0.1:8000 and create an account. Seven default categories are added for every new user.

## Structure
config/ settings and urls | tracker/ models, views, forms, urls | templates/ base and auth pages |
tracker/templates/tracker/ app pages | static/ css and js
