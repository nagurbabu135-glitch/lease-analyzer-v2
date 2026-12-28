import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "backend"))

import streamlit as st  # noqa: E402
from app import users  # noqa: E402
from app.ai import review_document  # noqa: E402
from app.analyzer import checklist_markdown  # noqa: E402

ICON = str(ROOT / "frontend" / "assets" / "icon.png")
st.set_page_config(page_title="Lease red-flag analyzer", page_icon=ICON, layout="wide")


def show_result(result, key):
    st.info(result["mode"])
    st.metric("Risk score", f"{result['risk_score']} / 100 ({result['risk_level']})")
    st.subheader("Side-by-side summary")
    st.dataframe(result["summary"], hide_index=True)

    st.subheader(f"Flagged clauses ({len(result['findings'])})")
    show = {"high": st.error, "medium": st.warning, "low": st.info}
    for item in result["findings"]:
        with st.expander(item["title"], expanded=item["severity"] == "high"):
            show[item["severity"]](item["explanation"])
            st.text(item["clause"])
            if item.get("verified") is False:
                st.warning("This quote was not found in the document text. Check it yourself.")
            st.write("Ask for: " + item["ask"])

    if result["needs_review"]:
        st.subheader("Also worth a look (rules only)")
        for item in result["needs_review"]:
            st.text(f"{item['title']}: {item['clause']}")

    st.subheader("What to negotiate")
    checklist = checklist_markdown(result)
    st.markdown(checklist)
    st.download_button("Download checklist", checklist, file_name="negotiation_checklist.md", key=key)
    st.caption(result["disclaimer"])


def login_page():
    _, middle, _ = st.columns([1, 1.3, 1])
    with middle:
        st.image(ICON, width=88)
        st.title("Read the fine print before you sign")
        st.write("Sign in to check a lease or contract and keep your reviews in one place.")
        sign_in, register = st.tabs(["Sign in", "Create account"])
        with sign_in, st.form("sign_in"):
            email = st.text_input("Email", key="si_email")
            password = st.text_input("Password", type="password", key="si_password")
            if st.form_submit_button("Sign in", type="primary", width="stretch"):
                try:
                    st.session_state.uid = users.authenticate(email, password)["id"]
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
        with register, st.form("register"):
            name = st.text_input("Name")
            new_email = st.text_input("Email")
            new_password = st.text_input("Password (10 characters or more)", type="password")
            if st.form_submit_button("Create account", width="stretch"):
                try:
                    users.create_user(new_email, name, new_password)
                    st.success("Account created. Open the Sign in tab to continue.")
                except ValueError as exc:
                    st.error(str(exc))


def analyze_page():
    st.title("Check a contract")
    st.caption("With an API key set, your contract is sent to Anthropic for review.")
    with st.form("contract"):
        upload = st.file_uploader("Contract PDF", type=["pdf"])
        pasted = st.text_area("Or paste the text", height=150, key="paste").strip()
        submitted = st.form_submit_button("Review contract", type="primary")
    if submitted:
        st.session_state.pop("result", None)
        if not (upload or pasted):
            st.warning("Add a PDF or paste the contract text first.")
            return
        try:
            with st.spinner("Reviewing the contract"):
                result = review_document(pasted or None, None if pasted else upload.getvalue())
        except (ValueError, RuntimeError) as exc:
            st.error(str(exc))
            return
        users.save_review(user["id"], "Pasted text" if pasted else upload.name, result)
        st.session_state.result = result
    if "result" in st.session_state:
        show_result(st.session_state.result, "current")


def history_page():
    st.title("My reviews")
    reviews = users.list_reviews(user["id"])
    if not reviews:
        st.write("No reviews yet. Check a contract and it will appear here.")
        return
    chosen = st.selectbox("Review", reviews, format_func=lambda r: f"{r['filename']}, {r['created_at']} UTC")
    show_result(chosen["result"], "history")


def admin_page():
    if user["role"] != "admin":
        st.stop()
    st.title("Users")
    everyone = users.list_users()
    st.dataframe(everyone, hide_index=True)
    others = [u for u in everyone if u["role"] != "admin"]
    if others:
        target = st.selectbox("Account", others, format_func=lambda u: u["email"])
        label = "Disable account" if target["active"] else "Enable account"
        if st.button(label):
            users.set_active(target["id"], not target["active"])
            st.rerun()


user = users.get_user(st.session_state.get("uid"))  # re-read each run, so disabling takes effect
if user is None:
    st.navigation([st.Page(login_page, title="Sign in")], position="hidden").run()
else:
    st.logo(ICON, size="large")
    pages = [st.Page(analyze_page, title="Check a contract", default=True),
             st.Page(history_page, title="My reviews")]
    if user["role"] == "admin":
        pages.append(st.Page(admin_page, title="Users (admin)"))
    current = st.navigation(pages)
    st.sidebar.write(f"Signed in as {user['name']}")
    if st.sidebar.button("Sign out"):
        st.session_state.clear()
        st.rerun()
    current.run()
