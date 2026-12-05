"""CampusFix - Smart College Problem Solver (Week 1-2 MVP).
Run with:  streamlit run app.py
"""
import os
import uuid
from pathlib import Path

import streamlit as st

import db

st.set_page_config(page_title="CampusFix", page_icon="🛠️", layout="centered")
db.init_db()

# Change this! Better: set it as an environment variable CAMPUSFIX_ADMIN_PASSWORD
ADMIN_PASSWORD = os.environ.get("CAMPUSFIX_ADMIN_PASSWORD", "admin123")


def save_photo(uploaded_file):
    """Save the uploaded photo into the uploads folder and return its path (or None)."""
    if uploaded_file is None:
        return None
    ext = Path(uploaded_file.name).suffix.lower()
    filename = f"{uuid.uuid4().hex}{ext}"
    path = db.UPLOAD_DIR / filename
    path.write_bytes(uploaded_file.getbuffer())
    return str(path)


def show_complaint(c, show_student=False):
    """Draw one complaint as a card."""
    with st.container(border=True):
        st.markdown(f"**#{c['id']} · {c['category']}** — {c['location']}")
        st.write(c["description"])
        if show_student:
            st.caption(f"By {c['student_name']} ({c['roll_no']})")
        st.caption(f"Status: **{c['status']}** · Reported: {c['created_at']} · Updated: {c['updated_at']}")
        if c["photo_path"] and Path(c["photo_path"]).exists():
            st.image(c["photo_path"], width=300)


def page_report():
    st.header("Report a problem")
    with st.form("report_form", clear_on_submit=True):
        name = st.text_input("Your name")
        roll_no = st.text_input("Roll number")
        category = st.selectbox("Category", db.CATEGORIES)
        location = st.selectbox("Location", db.LOCATIONS)
        description = st.text_area("Describe the problem (e.g. Fan not working in Room 204)")
        photo = st.file_uploader("Photo (optional)", type=["jpg", "jpeg", "png"])
        submitted = st.form_submit_button("Submit complaint")

    if submitted:
        if not name.strip() or not roll_no.strip() or not description.strip():
            st.error("Please fill name, roll number and description.")
        else:
            cid = db.add_complaint(name.strip(), roll_no.strip().upper(), category, location,
                                   description.strip(), save_photo(photo))
            st.success(f"Complaint submitted! Your complaint ID is #{cid}. "
                       "Use your roll number in 'Track my complaints' to see the status.")


def page_track():
    st.header("Track my complaints")
    roll_no = st.text_input("Enter your roll number")
    if roll_no.strip():
        complaints = db.get_complaints_by_roll(roll_no.strip().upper())
        if not complaints:
            st.info("No complaints found for this roll number.")
        for c in complaints:
            show_complaint(c)


def page_admin():
    st.header("Admin dashboard")
    password = st.sidebar.text_input("Admin password", type="password")
    if password != ADMIN_PASSWORD:
        st.info("Enter the admin password in the sidebar.")
        return

    all_c = db.get_all_complaints()
    col1, col2, col3 = st.columns(3)
    for col, s in zip((col1, col2, col3), db.STATUSES):
        col.metric(s, sum(1 for c in all_c if c["status"] == s))

    filter_status = st.selectbox("Show", ["All"] + db.STATUSES)
    complaints = db.get_all_complaints(filter_status)
    if not complaints:
        st.info("No complaints here.")

    for c in complaints:
        show_complaint(c, show_student=True)
        new_status = st.selectbox(
            f"Update status for #{c['id']}", db.STATUSES,
            index=db.STATUSES.index(c["status"]), key=f"status_{c['id']}",
        )
        if new_status != c["status"]:
            db.update_status(c["id"], new_status)
            st.rerun()


st.title("🛠️ CampusFix")
st.caption("Report college problems and track their resolution.")
page = st.sidebar.radio("Menu", ["Report a problem", "Track my complaints", "Admin"])

if page == "Report a problem":
    page_report()
elif page == "Track my complaints":
    page_track()
else:
    page_admin()
