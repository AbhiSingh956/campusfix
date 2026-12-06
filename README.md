# CampusFix - Smart College Problem Solver

Students report college problems (broken fan, dirty washroom, water issue) with a photo, and the admin tracks each one from Pending to In Progress to Resolved.

## Features
- Complaint form with category, location, description and photo
- Students track their complaints using their roll number
- Admin dashboard with status counts, filter and status update

## Tech Stack
Python, Streamlit, SQLite

## Run locally
pip install -r requirements.txt
streamlit run app.py

## Roadmap
- [ ] Login for students and admin
- [ ] Duplicate complaint detection
- [ ] Automatic priority suggestion
- [ ] Deploy on Streamlit Cloud