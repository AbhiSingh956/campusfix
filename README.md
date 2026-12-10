# CampusFix – College Complaint Tracker

**Live demo:** https://campusfix-abhi.streamlit.app

*Demo only. Register with a test account and do not use a real password.*

A web app where students report college problems (broken fans, washroom cleanliness, WiFi, etc.) with a photo, and admins track and resolve them.

## Features
- Login and register with hashed passwords (PBKDF2 + salt)
- Role-based access: students and admins see different menus
- Students report problems with category, location, description and optional photo
- Students see only their own complaints and their status
- Admin dashboard to view all complaints and update status (Pending / In Progress / Resolved)
- Duplicate complaint warning when a similar open complaint already exists
- Auto-detects complaint category from the description (keyword-based)

## Tech Stack
Python, Streamlit, SQLite

## Run locally
```
pip install -r requirements.txt
py -m streamlit run app.py
```

## Make a user an admin
After registering, run this once (replace the email):
```
py -c "import db; db.make_admin('your@email.com')"
```

## Roadmap
- Deployment on Streamlit Cloud
## Screenshots
![Report page](screenshots/report.png)