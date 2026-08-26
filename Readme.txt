Little Lemon - Django REST API
================================

Setup
-----
1. python -m venv venv
2. source venv/bin/activate  (Windows: venv\Scripts\activate)
3. pip install -r requirements.txt
4. Create a MySQL database named "littlelemon" and update the credentials
   in littlelemon/settings.py (DATABASES section).
5. python manage.py makemigrations
6. python manage.py migrate
7. python manage.py createsuperuser
8. python manage.py runserver

API endpoints for peer review (test with Insomnia or Postman)
---------------------------------------------------------------
Home page (static HTML):
  GET  /

Menu items:
  GET   /api/menu-items/
  POST  /api/menu-items/            (auth token required)
  GET   /api/menu-items/<id>/
  PUT   /api/menu-items/<id>/       (auth token required)
  DELETE /api/menu-items/<id>/      (auth token required)

Table bookings:
  GET   /api/bookings/
  POST  /api/bookings/              (auth token required)
  GET   /api/bookings/<id>/
  PUT   /api/bookings/<id>/         (auth token required)
  DELETE /api/bookings/<id>/        (auth token required)

User registration & authentication (Djoser):
  POST /auth/users/                 (register a new user)
  POST /auth/token/login/           (obtain auth token)
  POST /auth/token/logout/          (invalidate auth token)

Admin panel:
  /admin/

Notes for reviewers
--------------------
- For endpoints marked "auth token required", first register a user via
  /auth/users/, then log in via /auth/token/login/ to receive a token.
- In Insomnia, add header: Authorization: Token <your_token_here>
