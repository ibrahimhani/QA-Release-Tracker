import requests
from requests.auth import HTTPBasicAuth
import json, re

with open(r"H:\release_document_app\data.json") as f:
    data = json.load(f)

# ===== CONFIG =====
JIRA_BASE_URL = "https://ibrahimrashidmazumder.atlassian.net"
EMAIL = data["email"]
API_TOKEN = data["auth_token"]

# ===== UTILS =====
def detect_status(text):
    if not text:
        return None

    t = text.lower()
    t = re.sub(r"\s+", " ", t)

    if re.search(r"\bfixed\s*in\s*beta\b", t):
        return "Fixed in Beta"

    if re.search(r"\bready\s*to\s*merge\b", t):
        return "Ready to Merge"

    if re.search(r"\bin\s*progress\b", t) or "progress" in t:
        return "In Progress"

    return None

def extract_issue_no(text):
    match = re.search(r"Issue\s*No:\s*(\d+)", text, re.IGNORECASE)
    return match.group(1) if match else None

def build_comment_url(issue_key, comment_id):
    return f"{JIRA_BASE_URL}/browse/{issue_key}?focusedCommentId={comment_id}"

def extract_issue_key(jira_url):
    return jira_url.rstrip("/").split("/")[-1]

def is_qa_comment(text):
    lowered = text.lower()
    return any(variant in lowered for variant in ["issue no:"]) and any(title in lowered for title in ["title:"])

def extract_adf_text(content):
    """
    Extract plain text from Jira ADF JSON
    """
    text = ""

    for block in content:
        if "content" in block:
            for item in block["content"]:

                if item["type"] == "text":
                    text += item["text"]

                elif item["type"] == "hardBreak":
                    text += "\n"

                elif item["type"] == "inlineCard":
                    text += item["attrs"].get("url", "")

                elif item["type"] == "mention":
                    text += item["attrs"].get("text", "")

            text += "\n"

    return text.strip()

def parse_defect(text, commenter_name):
    issue_no = re.search(r"[Ii]ssue\s*[Nn]o:\s*(.*)", text)
    title = re.search(r"[Tt]itle:\s*(.*)", text)

    return {
        "issue_no": issue_no.group(1).strip() if issue_no else None,
        "title": title.group(1).strip() if title else None,
        "commenter": commenter_name
    }

# 
# def fetch_jira_defects(jira_url):

#     issue_key = extract_issue_key(jira_url)

#     url = f"{JIRA_BASE_URL}/rest/api/3/issue/{issue_key}/comment"

#     auth = HTTPBasicAuth(EMAIL, API_TOKEN)

#     headers = {
#         "Accept": "application/json"
#     }

#     response = requests.get(
#         url,
#         headers=headers,
#         auth=auth
#     )

#     if response.status_code != 200:
#         return {
#             "error": response.status_code,
#             "message": response.text
#         }

#     data = response.json()

#     comments = sorted(
#         data["comments"],
#         key=lambda x: x["created"]
#     )

#     issues = {}

#     replies = []

#     # ====================================
#     # PASS 1 → MAIN ISSUE COMMENTS
#     # ====================================
#     for comment in comments:

#         # Replies contain parentId
#         if "parentId" in comment:
#             replies.append(comment)
#             continue

#         body_content = comment["body"]["content"]

#         text = extract_adf_text(body_content)

#         name = comment["author"]["displayName"]

#         comment_id = str(comment["id"])

#         # Skip non-QA comments
#         if not is_qa_comment(text):
#             continue

#         parsed = parse_defect(text, name)

#         parsed["jira_ticket"] = issue_key

#         parsed["comment_url"] = build_comment_url(
#             issue_key,
#             comment_id
#         )

#         parsed["status"] = "To Do"

#         parsed["replies"] = []

#         issues[comment_id] = parsed

#         # print("RAW TEXT:")
#         # print(text)
#         # print("STATUS:", parsed["status"])
#         # print()

#     # ====================================
#     # PASS 2 → REPLY COMMENTS
#     # ====================================
#     for reply in replies:

#         parent_id = str(reply["parentId"])

#         # Skip if parent issue not found
#         if parent_id not in issues:
#             continue

#         reply_text = extract_adf_text(
#             reply["body"]["content"]
#         )

#         issues[parent_id]["replies"].append(
#             reply_text
#         )

#         lower_reply = reply_text.lower()

#         # STATUS DETECTION
#         if "in progress" in lower_reply:
#             issues[parent_id]["status"] = "In Progress"

#         elif "ready to merge" in lower_reply:
#             issues[parent_id]["status"] = "Ready to Merge"

#         elif "fixed in beta" in lower_reply:
#             issues[parent_id]["status"] = "Fixed in Beta"

#         else:
#             issues[parent_id]["status"] = "To Do"

#     return list(issues.values())

#============MAIN==============
def fetch_jira_defects(jira_url):

    issue_key = extract_issue_key(jira_url)

    url = f"{JIRA_BASE_URL}/rest/api/3/issue/{issue_key}/comment"

    auth = HTTPBasicAuth(EMAIL, API_TOKEN)

    headers = {
        "Accept": "application/json"
    }

    response = requests.get(
        url,
        headers=headers,
        auth=auth
    )

    if response.status_code != 200:
        return {
            "error": response.status_code,
            "message": response.text
        }

    data = response.json()

    comments = sorted(
        data["comments"],
        key=lambda x: x["created"]
    )

    issues = {}
    replies = []

    # ====================================
    # PASS 1 → MAIN ISSUE COMMENTS
    # ====================================
    for comment in comments:

        # Replies contain parentId
        if "parentId" in comment:
            replies.append(comment)
            continue

        body_content = comment["body"]["content"]

        text = extract_adf_text(body_content)

        name = comment["author"]["displayName"]

        comment_id = str(comment["id"])

        # Skip non-QA comments
        if not is_qa_comment(text):
            continue

        parsed = parse_defect(text, name)

        parsed["jira_ticket"] = issue_key

        parsed["comment_url"] = build_comment_url(
            issue_key,
            comment_id
        )

        parsed["status"] = "To Do"

        issues[comment_id] = parsed


    # ====================================
    # PASS 2 → REPLY COMMENTS (STATUS ONLY)
    # ====================================
    for reply in replies:

        parent_id = str(reply["parentId"])

        if parent_id not in issues:
            continue

        reply_text = extract_adf_text(
            reply["body"]["content"]
        )

        lower_reply = reply_text.lower()

        # STATUS DETECTION (no overwriting with To Do)
        if "in progress" in lower_reply:
            issues[parent_id]["status"] = "In Progress"

        elif "ready to merge" in lower_reply:
            issues[parent_id]["status"] = "Ready to Merge"

        elif "fixed in beta" in lower_reply:
            issues[parent_id]["status"] = "Fixed in Beta"


    return list(issues.values())


# lis = fetch_jira_defects("https://ibrahimrashidmazumder.atlassian.net/browse/KAN-4")
# print(lis)