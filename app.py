import streamlit as st
import pandas as pd

from fetchData.jiraFetch import fetch_jira_defects

st.title("QA Defect Dashboard")

jira_url = st.text_input("Enter Jira Ticket URL")

if st.button("Fetch Defects"):
    if jira_url:
        results = fetch_jira_defects(jira_url)

        # Handle errors
        if isinstance(results, dict) and "error" in results:
            st.error(results["message"])

        else:
            df = pd.DataFrame(results)

            st.success("Defects Fetched Successfully")

            if "comment_url" in df.columns:
                df["comment_url"] = df["comment_url"].apply(
                    lambda x: f'<a href="{x}" target="_blank">Open Comment</a>'
                )

            st.write(
                df.to_html(escape=False, index=False),
                unsafe_allow_html=True
            )

    else:
        st.error("Please enter Jira URL")