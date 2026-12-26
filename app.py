
import streamlit as st
import os
import uuid
from pathlib import Path
from datetime import date

from database.database import (
    create_table,
    save_item,
    get_items,
    get_user_items
)
from modules.smart_matching import find_matches
from modules.authentication import show_authentication

# ==========================================================
# 1. PAGE CONFIGURATION
# ==========================================================

st.set_page_config(
    page_title="FindIt AI | Smart Campus Lost & Found",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================================
# 2. PROJECT PATHS AND DATABASE
# ==========================================================

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"

UPLOAD_DIR.mkdir(exist_ok=True)

# Create database table if it does not already exist.
create_table()
# Initialize login session
if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False

if "user" not in st.session_state:
    st.session_state["user"] = None

# Protect the dashboard
if not st.session_state["logged_in"]:
    show_authentication()
    st.stop()

# ==========================================================
# 3. HELPER FUNCTIONS
# ==========================================================

def save_uploaded_image(uploaded_file):
    """
    Save an uploaded image with a unique filename.
    Returns the saved image path.
    """

    if uploaded_file is None:
        return ""

    extension = Path(uploaded_file.name).suffix.lower()

    allowed_extensions = [".jpg", ".jpeg", ".png"]

    if extension not in allowed_extensions:
        st.error("Please upload a JPG, JPEG or PNG image.")
        return None

    filename = f"{uuid.uuid4().hex}{extension}"
    file_path = UPLOAD_DIR / filename

    try:
        with open(file_path, "wb") as file:
            file.write(uploaded_file.getbuffer())

        return str(file_path)

    except OSError as error:
        st.error(f"Unable to save the image: {error}")
        return None


def display_item_image(image_path):
    """Display an item photograph if it exists."""

    if image_path and os.path.isfile(str(image_path)):
        st.image(image_path, use_container_width=True)
    else:
        st.caption("No photograph available.")


def display_reports(records):
    """Display lost and found reports."""

    if not records:
        st.info("No reports are available.")
        return

    for item in records:

        (
            item_id,
            item_name,
            category,
            description,
            location,
            item_date,
            status,
            image_path
        ) = item[:8]

        with st.container(border=True):

            image_col, details_col = st.columns([1, 2.5])

            with image_col:
                display_item_image(image_path)

            with details_col:

                st.subheader(item_name)

                if status == "Lost":
                    st.error("🔴 LOST ITEM")
                elif status == "Found":
                    st.success("🟢 FOUND ITEM")
                else:
                    st.info(f"Status: {status}")

                st.write(
                    f"**Category:** {category or 'Not specified'}"
                )

                st.write(
                    f"**Description:** {description or 'Not specified'}"
                )

                st.write(
                    f"**Location:** {location or 'Not specified'}"
                )

                st.write(
                    f"**Date:** {item_date or 'Not specified'}"
                )

                st.caption(f"Report ID: #{item_id}")



def display_match_item(item, heading):
    """Display one item from an AI match."""

    st.markdown(f"#### {heading}")

    if not item or len(item) < 8:
        st.info("Item information is unavailable.")
        return

    st.write(f"**Name:** {item[1]}")
    st.write(f"**Category:** {item[2] or 'Not specified'}")
    st.write(f"**Description:** {item[3] or 'Not specified'}")
    st.write(f"**Location:** {item[4] or 'Not specified'}")
    st.write(f"**Date:** {item[5] or 'Not specified'}")

    display_item_image(item[7])


def go_to_page(page_name):
    """Navigate to a selected application page."""

    st.session_state["navigation"] = page_name


def submit_item_report(
    item_name,
    category,
    description,
    location,
    item_date,
    status,
    uploaded_file
):
    """Validate and save a Lost or Found report."""

    if not item_name.strip():
        st.error("Please enter the item name.")
        return

    if not description.strip():
        st.error("Please enter the item description.")
        return

    if not location.strip():
        st.error("Please enter the location.")
        return

    image_path = save_uploaded_image(uploaded_file)

    if image_path is None:
        return

    try:
        save_item(
            item_name.strip(),
            category,
            description.strip(),
            location.strip(),
            str(item_date),
            status,
            image_path,
            user_id=st.session_state["user"]["id"]
        )

        st.success(
            f"Your {status.lower()} item report was submitted successfully!"
        )

        st.balloons()

    except Exception as error:
        st.error(f"Unable to save the report: {error}")


# ==========================================================
# 4. SIDEBAR NAVIGATION
# ==========================================================

with st.sidebar:

    st.title("🔍 FindIt AI")
    if st.session_state.get("user"):
        st.write(
            f"Welcome, {st.session_state['user']['full_name']}!"
        )

    if st.button("Logout", use_container_width=True):
        st.session_state["logged_in"] = False
        st.session_state["user"] = None
        st.rerun()
    st.caption("Smart Campus Lost & Found")

    st.divider()

    st.subheader("Navigation")

    page = st.radio(
        "Choose a page",
        [
            "Home",
            "Report Lost",
            "Report Found",
            "My Reports",
            "Search Items",
            "AI Matches"
        ],
        key="navigation",
        label_visibility="collapsed"
    )

    st.divider()

    st.subheader("About FindIt AI")

    st.write(
        "An intelligent campus platform designed to help "
        "students reconnect with their lost belongings."
    )

    st.divider()

    st.caption("Version 1.0 | MCA Project")


# ==========================================================
# 5. LOAD DATABASE RECORDS AND AI MATCHES
# ==========================================================

try:
    records = get_items()
    matches = find_matches()

except Exception as error:
    st.error(f"Unable to load application data: {error}")
    st.stop()


lost_count = sum(
    1 for item in records if item[6] == "Lost"
)

found_count = sum(
    1 for item in records if item[6] == "Found"
)

total_reports = len(records)

ai_matches_count = sum(
    1 for match in matches
    if match.get("score", 0) >= 0.15
)


# ==========================================================
# 6. APPLICATION HEADER
# ==========================================================

st.title("🔍 FindIt AI")

st.subheader(
    "Lost something? Let AI help you find it."
)

st.write(
    "An intelligent campus Lost & Found platform "
    "powered by smart matching technology."
)

st.divider()


# ==========================================================
# 7. HOME PAGE
# ==========================================================

if page == "Home":

    st.header("📊 Campus Overview")

    st.write(
        "Get a quick overview of campus Lost and Found activity."
    )

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "🔴 Lost Items",
            lost_count
        )

    with col2:
        st.metric(
            "🟢 Found Items",
            found_count
        )

    with col3:
        st.metric(
            "🤖 AI Matches",
            ai_matches_count
        )

    with col4:
        st.metric(
            "📦 Total Reports",
            total_reports
        )

    st.divider()

    st.header("🚀 Quick Actions")

    action1, action2, action3 = st.columns(3)

    with action1:

        with st.container(border=True):

            st.subheader("🔴 Report Lost")

            st.write(
                "Lost something on campus? "
                "Submit a report to find your belonging."
            )

            st.button(
                "Report Lost Item",
                key="home_lost",
                use_container_width=True,
                on_click=go_to_page,
                args=("Report Lost",)
            )

    with action2:

        with st.container(border=True):

            st.subheader("🟢 Report Found")

            st.write(
                "Found something? Help its owner "
                "recover their belonging."
            )

            st.button(
                "Report Found Item",
                key="home_found",
                use_container_width=True,
                on_click=go_to_page,
                args=("Report Found",)
            )

    with action3:

        with st.container(border=True):

            st.subheader("🤖 AI Matching")

            st.write(
                "Explore possible matches between "
                "lost and found reports."
            )

            st.button(
                "View AI Matches",
                key="home_matches",
                use_container_width=True,
                on_click=go_to_page,
                args=("AI Matches",)
            )

    st.divider()

    st.header("🕒 Recent Reports")

    if records:
        display_reports(records[:5])
    else:
        st.info(
            "No reports have been submitted yet. "
            "Start by reporting a lost or found item."
        )


# ==========================================================
# 8. REPORT LOST PAGE
# ==========================================================

elif page == "Report Lost":

    st.header("🔴 Report a Lost Item")

    st.write(
        "Enter the details of the item you have lost. "
        "Providing accurate information can help others identify it."
    )

    with st.container(border=True):

        with st.form(
            "lost_item_form",
            clear_on_submit=True
        ):

            item_name = st.text_input(
                "Item Name",
                placeholder="Example: Blue Notebook"
            )

            category = st.selectbox(
                "Item Category",
                [
                    "Electronics",
                    "Books & Stationery",
                    "Wallet & Money",
                    "Identity Documents",
                    "Clothing",
                    "Accessories",
                    "Other"
                ]
            )

            description = st.text_area(
                "Describe the lost item",
                placeholder=(
                    "Mention its colour, brand, appearance "
                    "and other identifying details."
                )
            )

            location = st.text_input(
                "Where did you lose it?",
                placeholder="Example: University Library"
            )

            item_date = st.date_input(
                "Date Lost",
                value=date.today()
            )

            uploaded_file = st.file_uploader(
                "Upload Item Photograph",
                type=["jpg", "jpeg", "png"],
                key="lost_image"
            )

            submitted = st.form_submit_button(
                "Submit Lost Report",
                use_container_width=True
            )

            if submitted:

                submit_item_report(
                    item_name,
                    category,
                    description,
                    location,
                    item_date,
                    "Lost",
                    uploaded_file
                )


# ==========================================================
# 9. REPORT FOUND PAGE
# ==========================================================

elif page == "Report Found":

    st.header("🟢 Report a Found Item")

    st.write(
        "Found an item on campus? Submit its details "
        "to help its owner recover it."
    )

    with st.container(border=True):

         with st.form(
            "found_item_form",
            clear_on_submit=True
        ):

            item_name = st.text_input(
                "Item Name",
                placeholder="Example: Black Wallet"
            )

            category = st.selectbox(
                "Item Category",
                [
                    "Electronics",
                    "Books & Stationery",
                    "Wallet & Money",
                    "Identity Documents",
                    "Clothing",
                    "Accessories",
                    "Other"
                ]
            )

            description = st.text_area(
                "Describe the found item",
                placeholder=(
                    "Mention its colour, brand, appearance "
                    "and other identifying details."
                )
            )

            location = st.text_input(
                "Where did you find it?",
                placeholder="Example: University Canteen"
            )

            item_date = st.date_input(
                "Date Found",
                value=date.today()
            )

            uploaded_file = st.file_uploader(
                "Upload Item Photograph",
                type=["jpg", "jpeg", "png"],
                key="found_image"
            )

            submitted = st.form_submit_button(
                "Submit Found Report",
                use_container_width=True
            )

            if submitted:

                submit_item_report(
                    item_name,
                    category,
                    description,
                    location,
                    item_date,
                    "Found",
                    uploaded_file
                )

# ==========================================================
# MY REPORTS PAGE
# ==========================================================

elif page == "My Reports":

    st.header("📁 My Reports")

    st.write(
        "View all Lost and Found reports submitted "
        "through your account."
    )

    user_id = st.session_state["user"]["id"]

    my_records = get_user_items(user_id)

    st.metric("My Total Reports", len(my_records))

    st.divider()

    if my_records:
        display_reports(my_records)
    else:
        st.info(
            "You haven't submitted any reports yet."
        )
# ==========================================================
# 10. SEARCH ITEMS PAGE
# ==========================================================

elif page == "Search Items":

    st.header("🔎 Search Lost & Found Reports")

    st.write(
        "Find an item using its name, category, "
        "description or location."
    )

    with st.container(border=True):

        search_query = st.text_input(
            "Search for an item",
            placeholder=(
                "Example: Blue Notebook, Wallet, Mobile Phone..."
            )
        )

        status_filter = st.selectbox(
            "Filter by Status",
            [
                "All",
                "Lost",
                "Found"
            ]
        )

    query = search_query.lower().strip()

    filtered_records = []

    for item in records:

        searchable_text = " ".join(
            str(item[index] or "").lower()
            for index in [1, 2, 3, 4]
        )

        matches_query = (
            not query or query in searchable_text
        )

        matches_status = (
            status_filter == "All"
            or item[6] == status_filter
        )

        if matches_query and matches_status:
            filtered_records.append(item)

    st.divider()

    st.subheader(
        f"Search Results ({len(filtered_records)})"
    )

    if filtered_records:
        display_reports(filtered_records)
    else:
        st.warning(
            "No matching reports found. "
            "Try another search term or filter."
        )


# ==========================================================
# 11. AI MATCHES PAGE
# ==========================================================

elif page == "AI Matches":

    st.header("🤖 AI-Powered Item Matching")

    st.write(
        "FindIt AI compares lost and found reports "
        "to identify potentially similar belongings."
    )

    st.info(
        "The current matching engine uses text similarity, "
        "category and location information. "
        "Image-based AI matching is a future enhancement."
    )

    st.divider()

    visible_matches = [
        match for match in matches
        if match.get("score", 0) >= 0.15
    ]

    if not visible_matches:

        st.warning(
            "No possible matches found yet. "
            "Submit both Lost and Found reports "
            "to generate matching suggestions."
        )

    else:

        st.success(
            f"{len(visible_matches)} possible match(es) identified."
        )

        for index, match in enumerate(
            visible_matches,
            start=1
        ):

            lost_item = match.get("lost", ())
            found_item = match.get("found", ())

            score = float(match.get("score", 0))

            percentage = max(
                0,
                min(score * 100, 100)
            )

            with st.container(border=True):

                st.subheader(
                    f"✨ Possible Match #{index}"
                )

                st.metric(
                    "AI Similarity Score",
                    f"{percentage:.2f}%"
                )

                st.progress(percentage / 100)

                if score >= 0.70:

                    st.success(
                        "Strong candidate match. "
                        "Please verify the details manually."
                    )

                elif score >= 0.40:

                    st.info(
                        "Promising candidate. "
                        "Manual verification is recommended."
                    )

                else:

                    st.warning(
                        "Low similarity candidate. "
                        "Manual verification is required."
                    )

                lost_col, found_col = st.columns(2)

                with lost_col:

                    display_match_item(
                        lost_item,
                        "🔴 Lost Item"
                    )

                with found_col:

                    display_match_item(
                        found_item,
                        "🟢 Found Item"
                    )

                st.caption(
                    "AI suggestions are not confirmed matches. "
                    "The item owner should verify the details."
                )


# ==========================================================
# 12. FOOTER
# ==========================================================

st.divider()

st.caption(
    "FindIt AI | Smart Campus Lost & Found Management System"
)

st.caption(
    "Helping people reconnect with their belongings."
)
