import streamlit as st
import pandas as pd

from fetchData.jiraFetch import fetch_jira_defects

if "show_format_mismatch_urls" not in st.session_state:
    st.session_state.show_format_mismatch_urls = False

st.title("QA Defect Dashboard")

jira_url = st.text_input("Enter Jira Ticket URL")

if st.button("Fetch Defects"):
    if jira_url:
        results = fetch_jira_defects(jira_url)

        # Handle errors
        if isinstance(results, dict) and "error" in results:
            st.error(results["message"])
            st.session_state.pop("last_defects", None)
            st.session_state.pop("last_format_mismatches", None)

        else:
            st.session_state.last_defects = results["defects"]
            st.session_state.last_format_mismatches = results[
                "format_mismatches"
            ]
            st.session_state.show_format_mismatch_urls = False
            st.success("Defects Fetched Successfully")

    else:
        st.error("Please enter Jira URL")

if "last_defects" in st.session_state:
    defects = st.session_state.last_defects
    mismatch_rows = st.session_state.get("last_format_mismatches") or []

    df = pd.DataFrame(defects)

    if not df.empty and "comment_url" in df.columns:
        df["comment_url"] = df["comment_url"].apply(
            lambda x: f'<a href="{x}" target="_blank">Open Comment</a>'
        )

    if df.empty:
        st.caption("No QA-formatted defects found for this ticket.")
    else:
        st.write(df.to_html(escape=False, index=False), unsafe_allow_html=True)

    st.subheader("Format mismatch URLs list")
    if st.button(
        "Hide URLs" if st.session_state.show_format_mismatch_urls else "Show URLs",
        key="toggle_format_mismatch_urls",
    ):
        st.session_state.show_format_mismatch_urls = (
            not st.session_state.show_format_mismatch_urls
        )

    if st.session_state.show_format_mismatch_urls:
        if mismatch_rows:
            df_mismatch = pd.DataFrame(mismatch_rows)
            df_mismatch = df_mismatch.rename(
                columns={"author": "Author", "comment_url": "Comment URL"}
            )
            df_mismatch["Comment URL"] = df_mismatch["Comment URL"].apply(
                lambda u: f'<a href="{u}" target="_blank">Open Comment</a>'
            )
            st.write(
                df_mismatch.to_html(escape=False, index=False),
                unsafe_allow_html=True,
            )
        else:
            st.caption("No top-level comments with a format mismatch for this ticket.")