"""Streamlit UI for the Freelance Agent."""

import asyncio
import os
import tempfile
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv
load_dotenv()

import streamlit as st

from freelance_agent.cv_parser import InvalidFileError, UnreadablePDFError, parse_cv
from freelance_agent.aggregator import summarize_by_platform
from freelance_agent.project_searcher import search_projects
from freelance_agent.proposal_generator import generate_proposal
from freelance_agent.outreach_generator import OutreachKit, generate_outreach
from freelance_agent.models import CVProfile, Project, NOT_AVAILABLE

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Freelance Agent",
    page_icon="🤖",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------

defaults = {
    "profile": None,
    "projects": [],
    "platform_summary": {},
    "search_errors": {},
    "selected_project": None,
    "proposal": "",
    "outreach": None,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_PLATFORM_COLORS = {
    "Arbeitnow": "#4f46e5",
    "Jobicy":    "#0ea5e9",
    "RemoteOK":  "#10b981",
}

def _badge(text: str, color: str = "#888") -> str:
    return (
        f'<span style="background:{color};color:#fff;padding:2px 10px;'
        f'border-radius:12px;font-size:0.72rem;font-weight:600;">{text}</span>'
    )

def _platform_badge(platform: str) -> str:
    return _badge(platform, _PLATFORM_COLORS.get(platform, "#64748b"))

def _relevance_bar(score: float) -> str:
    pct = int(score * 100)
    color = "#10b981" if pct >= 60 else "#f59e0b" if pct >= 30 else "#ef4444"
    return (
        f'<div style="display:flex;align-items:center;gap:8px;margin:4px 0;">'
        f'<div style="flex:1;background:#e2e8f0;border-radius:4px;height:6px;">'
        f'<div style="width:{pct}%;background:{color};height:6px;border-radius:4px;"></div>'
        f'</div>'
        f'<span style="font-size:0.75rem;color:#64748b;min-width:32px;">{pct}%</span>'
        f'</div>'
    )

def _run_async(coro):
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                return pool.submit(asyncio.run, coro).result()
        return loop.run_until_complete(coro)
    except RuntimeError:
        return asyncio.run(coro)

def _linkedin_search_url(company: str) -> str:
    return f"https://www.linkedin.com/search/results/companies/?keywords={quote_plus(company)}"

def _google_search_url(company: str, job_title: str) -> str:
    q = f"{company} {job_title} contact email"
    return f"https://www.google.com/search?q={quote_plus(q)}"

def _whatsapp_url(message: str) -> str:
    return f"https://wa.me/?text={quote_plus(message)}"

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

with st.sidebar:
    st.title("🤖 Freelance Agent")
    st.caption("Find jobs & reach out — no subscription needed")
    st.divider()

    st.subheader("🔑 OpenAI API Key")
    existing_key = os.environ.get("OPENAI_API_KEY", "")
    api_key_input = st.text_input(
        "API Key", value=existing_key, type="password",
        placeholder="sk-...", label_visibility="collapsed",
    )
    if api_key_input:
        os.environ["OPENAI_API_KEY"] = api_key_input
    elif not existing_key:
        st.warning("Enter your OpenAI API key to continue.")

    existing_base = os.environ.get("OPENAI_BASE_URL", "")
    base_url_input = st.text_input(
        "Base URL (proxy)", value=existing_base,
        placeholder="https://api.openai.com/v1",
    )
    if base_url_input:
        os.environ["OPENAI_BASE_URL"] = base_url_input

    st.divider()
    st.subheader("1. Upload your CV")
    uploaded = st.file_uploader("PDF only", type=["pdf"], label_visibility="collapsed")

    if uploaded and st.button(
        "Parse CV", use_container_width=True, type="primary",
        disabled=not (api_key_input or existing_key),
    ):
        with st.spinner("Extracting your profile…"):
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
                tmp.write(uploaded.read())
                tmp_path = tmp.name
            try:
                st.session_state.profile = parse_cv(tmp_path)
                st.session_state.projects = []
                st.session_state.selected_project = None
                st.session_state.proposal = ""
                st.session_state.outreach = None
                st.success("CV parsed!")
            except InvalidFileError as e:
                st.error(f"Invalid file: {e}")
            except UnreadablePDFError as e:
                st.error(f"Unreadable PDF: {e}")
            finally:
                Path(tmp_path).unlink(missing_ok=True)

    if st.session_state.profile:
        p = st.session_state.profile
        st.divider()
        st.markdown(f"**{p.name}**")
        st.caption(p.summary)
        if p.skills:
            st.markdown(" ".join(f"`{s}`" for s in p.skills))

    st.divider()
    st.subheader("2. Search jobs")
    if st.button(
        "Search now", use_container_width=True,
        disabled=st.session_state.profile is None,
    ):
        with st.spinner("Searching Arbeitnow, Jobicy, RemoteOK…"):
            projects, errors = _run_async(search_projects(st.session_state.profile))
            st.session_state.projects = projects
            st.session_state.platform_summary = summarize_by_platform(projects)
            st.session_state.search_errors = errors
            st.session_state.selected_project = None
            st.session_state.proposal = ""
            st.session_state.outreach = None
        if projects:
            st.success(f"Found {len(projects)} jobs")
        else:
            st.warning("No jobs found.")
        for platform, msg in errors.items():
            st.warning(f"{platform}: {msg}")

# ---------------------------------------------------------------------------
# Main area — landing
# ---------------------------------------------------------------------------

if not st.session_state.profile:
    st.markdown(
        """
        <div style="text-align:center;padding:80px 20px;">
            <h1 style="font-size:2.5rem;">🤖 Freelance Agent</h1>
            <p style="font-size:1.1rem;color:#64748b;max-width:520px;margin:0 auto;">
                Upload your CV, discover matching remote jobs, and get a full
                <strong>outreach kit</strong> — proposal, cold email, LinkedIn message,
                and WhatsApp message — ready to send without any platform subscription.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.stop()

# ---------------------------------------------------------------------------
# Platform summary
# ---------------------------------------------------------------------------

if st.session_state.platform_summary:
    cols = st.columns(len(st.session_state.platform_summary) + 1)
    cols[0].metric("Total jobs", len(st.session_state.projects))
    for i, (platform, count) in enumerate(st.session_state.platform_summary.items(), 1):
        cols[i].metric(platform, count)
    st.divider()

if not st.session_state.projects:
    st.info("Click **Search now** in the sidebar to find matching jobs.")
    st.stop()

# ---------------------------------------------------------------------------
# Two-column layout: job list | outreach panel
# ---------------------------------------------------------------------------

left, right = st.columns([3, 2], gap="large")

# ---- LEFT: job cards -------------------------------------------------------

with left:
    st.subheader(f"Jobs ({len(st.session_state.projects)})")

    for project in st.session_state.projects:
        is_selected = (
            st.session_state.selected_project is not None
            and st.session_state.selected_project.id == project.id
        )

        with st.container(border=True):
            # Header row
            h1, h2 = st.columns([5, 1])
            with h1:
                st.markdown(f"**{project.title}**")
            with h2:
                st.markdown(_platform_badge(project.platform), unsafe_allow_html=True)

            st.markdown(_relevance_bar(project.relevance_score), unsafe_allow_html=True)

            # Meta row
            meta = []
            if project.budget != NOT_AVAILABLE:
                meta.append(f"💰 {project.budget}")
            if project.posted_date != NOT_AVAILABLE:
                meta.append(f"📅 {project.posted_date}")
            if project.owner.company != NOT_AVAILABLE:
                meta.append(f"🏢 {project.owner.company}")
            if meta:
                st.caption("  ·  ".join(meta))

            # Owner contact links
            contact_links = []
            if project.owner.website != NOT_AVAILABLE:
                contact_links.append(f"[🌐 Website]({project.owner.website})")
            if project.owner.linkedin_url != NOT_AVAILABLE:
                contact_links.append(f"[💼 LinkedIn]({project.owner.linkedin_url})")
            elif project.owner.company != NOT_AVAILABLE:
                contact_links.append(
                    f"[💼 Find on LinkedIn]({_linkedin_search_url(project.owner.company)})"
                )
            if project.owner.contact != NOT_AVAILABLE:
                contact_links.append(f"📧 `{project.owner.contact}`")
            # Always offer a Google search for contact info
            if project.owner.company != NOT_AVAILABLE:
                contact_links.append(
                    f"[🔍 Find contact]({_google_search_url(project.owner.company, project.title)})"
                )
            if contact_links:
                st.markdown("  ·  ".join(contact_links))

            # Description
            if project.description and project.description != NOT_AVAILABLE:
                with st.expander("Description"):
                    st.write(
                        project.description[:600]
                        + ("…" if len(project.description) > 600 else "")
                    )

            # Action buttons
            b1, b2, b3 = st.columns([3, 2, 2])
            with b1:
                label = "✍️ Generate outreach kit" if not is_selected else "🔄 Regenerate"
                if st.button(label, key=f"gen_{project.id}", use_container_width=True, type="primary"):
                    st.session_state.selected_project = project
                    with st.spinner("Generating proposal & outreach messages…"):
                        st.session_state.proposal = generate_proposal(
                            st.session_state.profile, project
                        )
                        st.session_state.outreach = generate_outreach(
                            st.session_state.profile, project
                        )
                    st.rerun()
            with b2:
                if project.url != NOT_AVAILABLE:
                    st.link_button("View job →", project.url, use_container_width=True)
            with b3:
                if project.owner.company != NOT_AVAILABLE:
                    st.link_button(
                        "💼 LinkedIn",
                        _linkedin_search_url(project.owner.company),
                        use_container_width=True,
                    )

# ---- RIGHT: outreach panel -------------------------------------------------

with right:
    proj = st.session_state.selected_project
    outreach: OutreachKit | None = st.session_state.outreach

    if not outreach:
        st.subheader("Outreach Kit")
        st.info("Click **Generate outreach kit** on any job to get your personalised messages.")
        st.stop()

    st.subheader("Outreach Kit")
    if proj:
        company_display = proj.owner.company if proj.owner.company != NOT_AVAILABLE else proj.platform
        st.caption(f"For **{proj.title}** @ {company_display}")

    tab_proposal, tab_email, tab_linkedin, tab_whatsapp = st.tabs([
        "📄 Proposal", "📧 Cold Email", "💼 LinkedIn", "💬 WhatsApp"
    ])

    # --- Proposal tab ---
    with tab_proposal:
        st.text_area(
            "proposal", value=st.session_state.proposal,
            height=380, label_visibility="collapsed",
        )
        st.download_button(
            "⬇️ Download proposal", data=st.session_state.proposal,
            file_name="proposal.txt", mime="text/plain",
            use_container_width=True,
        )

    # --- Cold Email tab ---
    with tab_email:
        st.markdown("**Subject line**")
        st.code(outreach.cold_email_subject, language=None)
        st.markdown("**Email body**")
        st.text_area(
            "email_body", value=outreach.cold_email_body,
            height=300, label_visibility="collapsed",
        )
        full_email = f"Subject: {outreach.cold_email_subject}\n\n{outreach.cold_email_body}"
        st.download_button(
            "⬇️ Download email", data=full_email,
            file_name="cold_email.txt", mime="text/plain",
            use_container_width=True,
        )
        if proj and proj.owner.contact != NOT_AVAILABLE and "@" in proj.owner.contact:
            mailto = (
                f"mailto:{proj.owner.contact}"
                f"?subject={quote_plus(outreach.cold_email_subject)}"
                f"&body={quote_plus(outreach.cold_email_body)}"
            )
            st.link_button("📧 Open in email client", mailto, use_container_width=True)

    # --- LinkedIn tab ---
    with tab_linkedin:
        st.markdown("**Connection request message** *(max 300 chars)*")
        msg = outreach.linkedin_message
        char_color = "red" if len(msg) > 300 else "green"
        st.text_area(
            "linkedin_msg", value=msg,
            height=160, label_visibility="collapsed",
        )
        st.markdown(
            f'<span style="color:{char_color};font-size:0.8rem;">{len(msg)}/300 characters</span>',
            unsafe_allow_html=True,
        )
        if proj and proj.owner.company != NOT_AVAILABLE:
            st.link_button(
                "💼 Find company on LinkedIn",
                _linkedin_search_url(proj.owner.company),
                use_container_width=True,
            )
        if proj and proj.owner.linkedin_url != NOT_AVAILABLE:
            st.link_button(
                "💼 Go to LinkedIn profile",
                proj.owner.linkedin_url,
                use_container_width=True,
            )

    # --- WhatsApp tab ---
    with tab_whatsapp:
        st.markdown("**WhatsApp message**")
        st.text_area(
            "whatsapp_msg", value=outreach.whatsapp_message,
            height=260, label_visibility="collapsed",
        )
        st.link_button(
            "💬 Open in WhatsApp",
            _whatsapp_url(outreach.whatsapp_message),
            use_container_width=True,
        )
        st.caption(
            "This opens WhatsApp Web with the message pre-filled. "
            "You'll need to select or enter the recipient's number."
        )
