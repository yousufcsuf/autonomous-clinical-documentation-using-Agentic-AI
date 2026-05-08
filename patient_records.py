import streamlit as st

from app_data import conn, get_patient_by_id


def render() -> None:
    st.title("Patient Records")

    tab_edit, tab_new, tab_del = st.tabs(["View/Edit Profile", "Add New Patient", "Delete Record"])

    with tab_edit:
        p_data = get_patient_by_id(st.session_state.selected_patient_id)
        if p_data:
            with st.form("edit_form"):
                st.subheader(f"Editing ID: {p_data['patient_id']}")
                col1, col2 = st.columns(2)

                with col1:
                    u_name = st.text_input("Name", value=p_data["name"])
                    u_dob = st.text_input("DOB (YYYY-MM-DD)", value=p_data["dob"] or "")

                with col2:
                    g_opts = ["Male", "Female", "Other", "Prefer not to say"]
                    u_gender = st.selectbox(
                        "Gender",
                        g_opts,
                        index=g_opts.index(p_data["gender"]) if p_data["gender"] in g_opts else 3,
                    )
                    u_contact = st.text_input("Contact Info", value=p_data["contact_info"] or "")

                if st.form_submit_button("Update Patient Info"):
                    conn.execute(
                        """
                        UPDATE patient
                        SET name = ?, dob = ?, gender = ?, contact_info = ?
                        WHERE patient_id = ?
                        """,
                        (u_name.strip(), u_dob, u_gender, u_contact, p_data["patient_id"]),
                    )
                    conn.commit()
                    st.success("Record updated successfully!")
                    st.rerun()
        else:
            st.info("Select a patient from the sidebar.")

    with tab_new:
        st.subheader("Register New Patient")
        with st.form("add_form"):
            n_name = st.text_input("Full Name")
            n_dob = st.text_input("DOB (YYYY-MM-DD)")
            n_gender = st.selectbox("Gender", ["Male", "Female", "Other", "Prefer not to say"], index=3)
            n_contact = st.text_input("Contact Info")

            if st.form_submit_button("Create Record"):
                if n_name.strip():
                    cur = conn.execute(
                        "INSERT INTO patient (name, dob, gender, contact_info) VALUES (?, ?, ?, ?)",
                        (n_name.strip(), n_dob, n_gender, n_contact),
                    )
                    conn.commit()
                    st.session_state.selected_patient_id = cur.lastrowid
                    st.success("Patient created!")
                    st.rerun()
                else:
                    st.error("Name is required.")

    with tab_del:
        p_data = get_patient_by_id(st.session_state.selected_patient_id)
        if p_data:
            st.warning(f"Delete record for **{p_data['name']}**?")
            if st.button("Confirm Delete", type="primary"):
                conn.execute("DELETE FROM patient WHERE patient_id = ?", (p_data["patient_id"],))
                conn.commit()
                st.session_state.selected_patient_id = None
                st.rerun()
        else:
            st.info("No patient selected.")
