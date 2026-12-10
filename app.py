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
db.ensure_admin(os.environ.get("CAMPUSFIX_ADMIN_EMAIL"), os.environ.get("CAMPUSFIX_ADMIN_PASSWORD"))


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
        name = st.text_input("Your name", value=st.session_state.user["name"], disabled=True)
        roll_no = st.text_input("Roll number")
        category = st.selectbox("Category", ["Auto-detect from description"] + db.CATEGORIES)
        location = st.selectbox("Location", db.LOCATIONS)
        description = st.text_area("Describe the problem (e.g. Fan not working in Room 204)")
        photo = st.file_uploader("Photo (optional)", type=["jpg", "jpeg", "png"])
        submitted = st.form_submit_button("Submit complaint")

    if submitted:
        if not name.strip() or not roll_no.strip() or not description.strip():
            st.error("Please fill name, roll number and description.")
        else:
            if category == "Auto-detect from description": category = db.suggest_category(description) or "Other"
            similar = db.find_similar_complaint(category, location)
            cid = db.add_complaint(name.strip(), roll_no.strip().upper(), category, location,
                                   description.strip(), save_photo(photo))
            db.set_complaint_user(cid, st.session_state.user["email"])
            if similar: st.warning(f"Note: a similar complaint (#{similar}) is already open for this category and location.")
            st.success(f"Complaint submitted! Your complaint ID is #{cid}. "
                       "Check 'Track my complaints' to see the status.")


def page_track():
    st.header("Track my complaints")
    complaints = db.get_complaints_by_email(st.session_state.user["email"])
    if not complaints:
        st.info("You haven't reported any complaints yet.")
    for c in complaints:
        show_complaint(c)


def page_admin():
    st.header("Admin dashboard")
    if st.session_state.user["role"] != "admin":
        st.error("Admin access only.")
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

if "user" not in st.session_state:
    st.session_state.user = db.get_user_by_token(st.query_params.get("s"))


def page_auth():
    tab1, tab2 = st.tabs(["Login", "Register"])
    with tab1:
        email = st.text_input("Email", key="login_email")
        password = st.text_input("Password", type="password", key="login_pw")
        if st.button("Login"):
            user = db.login_user(email, password)
            if user:
                st.session_state.user = user
                st.query_params["s"] = db.create_session(user["email"])
                st.rerun()
            else:
                st.error("Wrong email or password")
    with tab2:
        name = st.text_input("Name", key="reg_name")
        email = st.text_input("Email", key="reg_email")
        password = st.text_input("Password", type="password", key="reg_pw")
        if st.button("Register"):
            if not name or not email or len(password) < 6:
                st.error("Fill all fields (password min 6 characters)")
            elif db.register_user(name, email, password):
                st.success("Registered! Now go to the Login tab.")
            else:
                st.error("This email is already registered")


if st.session_state.user is None:
    page_auth()
    st.stop()

st.sidebar.write(f"👤 {st.session_state.user['name']}")
if st.sidebar.button("Logout"):
    db.delete_session(st.query_params.get("s"))
    st.query_params.clear()
    st.session_state.user = None
    st.rerun()
if st.session_state.user["role"] == "admin":
    menu = ["Report a problem", "Track my complaints", "Admin"]
else:
    menu = ["Report a problem", "Track my complaints"]
page = st.sidebar.radio("Menu", menu)
if page == "Report a problem":
    page_report()
elif page == "Track my complaints":
    page_track()
else:
    page_admin()
