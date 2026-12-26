
import re
import streamlit as st

from database.database import (
    register_user,
    authenticate_user
)


def show_authentication():

    st.title("🔍 FindIt AI")
    st.subheader("Smart Campus Lost & Found")
    st.write("Sign in or create an account to continue.")

    st.divider()

    login_tab, register_tab = st.tabs(
        ["Login", "Create Account"]
    )

    # ---------------------------------
    # LOGIN
    # ---------------------------------

    with login_tab:

        st.subheader("Welcome Back")

        with st.form("login_form"):

            email = st.text_input(
                "Personal Email",
                placeholder="example@gmail.com"
            )

            password = st.text_input(
                "Password",
                type="password"
            )

            submitted = st.form_submit_button(
                "Login",
                use_container_width=True
            )

            if submitted:

                if not email.strip() or not password:
                    st.error("Please enter your email and password.")

                else:

                    user = authenticate_user(email, password)

                    if user:

                        st.session_state["logged_in"] = True
                        st.session_state["user"] = user

                        st.success("Login successful!")
                        st.rerun()

                    else:
                        st.error("Incorrect email or password.")

    # ---------------------------------
    # REGISTRATION
    # ---------------------------------

    with register_tab:

        st.subheader("Create Your Account")

        with st.form("registration_form"):

            full_name = st.text_input(
                "Full Name",
                placeholder="Enter your full name"
            )

            email = st.text_input(
                "Personal Email Address",
                placeholder="example@gmail.com",
                key="register_email"
            )

            password = st.text_input(
                "Create Password",
                type="password",
                key="register_password"
            )

            confirm_password = st.text_input(
                "Confirm Password",
                type="password"
            )

            submitted = st.form_submit_button(
                "Create Account",
                use_container_width=True
            )

            if submitted:

                full_name = full_name.strip()
                email = email.strip().lower()

                if not full_name or not email or not password:
                    st.error("Please complete all required fields.")

                elif not re.fullmatch(
                    r"[^@\s]+@[^@\s]+\.[^@\s]+",
                    email
                ):
                    st.error("Please enter a valid email address.")

                elif len(password) < 8:
                    st.error("Password must contain at least 8 characters.")

                elif password != confirm_password:
                    st.error("Passwords do not match.")

                else:

                    success, message = register_user(
                        full_name,
                        email,
                        password
                    )

                    if success:
                        st.success(
                            "Account created successfully! "
                            "You can now log in."
                        )

                    else:
                        st.error(message)
