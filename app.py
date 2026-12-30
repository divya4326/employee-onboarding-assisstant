
import streamlit as st
import hashlib

from ingest import build_knowledge_base
from core.vectorstore import load_vectorstore
from services.rag_chain import get_response


# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="OnboardAI | Employee Assistant",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==================================================
# 2. DARK THEME CSS
# ==================================================

st.markdown("""
<style>

.stApp {
    background-color: #0b0d14;
    color: #e8eaf2;
}

#MainMenu, footer {
    visibility: hidden;
}

header[data-testid="stHeader"] {
    background: transparent;
}

.block-container {
    max-width: 1150px;
    padding-top: 2rem;
    padding-bottom: 5rem;
}

/* Sidebar */

section[data-testid="stSidebar"] {
    background-color: #111521;
    border-right: 1px solid #252b3b;
}

section[data-testid="stSidebar"] > div {
    padding-top: 2rem;
}

/* Headings */

h1, h2, h3 {
    color: #f5f6ff !important;
}

p, label {
    color: #b9bfd0;
}

/* Brand */

.sidebar-brand {
    font-size: 27px;
    font-weight: 800;
    color: #ffffff;
    letter-spacing: -1px;
}

.sidebar-subtitle {
    color: #929bb0;
    font-size: 13px;
    margin-top: 8px;
}

.brand-icon {
    display: inline-flex;
    width: 43px;
    height: 43px;
    align-items: center;
    justify-content: center;
    border-radius: 13px;
    background: linear-gradient(135deg, #7564ff, #a855f7);
    font-size: 23px;
    margin-right: 10px;
}

/* Hero */

.hero {
    padding: 42px 38px;
    border-radius: 22px;
    background:
        radial-gradient(
            circle at top right,
            rgba(124, 92, 255, 0.20),
            transparent 40%
        ),
        linear-gradient(135deg, #171d30, #111521);
    border: 1px solid #292f45;
    margin-bottom: 30px;
}

.hero-title {
    font-size: 38px;
    font-weight: 800;
    color: #ffffff;
    letter-spacing: -1.2px;
}

.hero-description {
    color: #aeb7cc;
    font-size: 15px;
    margin-top: 12px;
    line-height: 1.8;
}

/* Section title */

.section-heading {
    color: #e9eaff;
    font-size: 18px;
    font-weight: 700;
    margin: 22px 0 15px 0;
}

/* Chat messages */

.stChatMessage {
    background: #141a28 !important;
    border: 1px solid #252d40 !important;
    border-radius: 16px !important;
    padding: 15px !important;
    margin-bottom: 14px !important;
}

/* Chat input */

.stChatInput {
    background: #171d2b !important;
    border: 1px solid #353e55 !important;
    border-radius: 15px !important;
}

.stChatInput textarea {
    color: #ffffff !important;
}

/* Buttons */

.stButton > button {
    background: #1a2030;
    color: #e5e8f4;
    border: 1px solid #343d54;
    border-radius: 12px;
    min-height: 45px;
    transition: 0.2s ease;
}

.stButton > button:hover {
    background: #292344;
    border-color: #9274ff;
    color: white;
}

/* Upload area */

[data-testid="stFileUploader"] {
    background: #171d2b;
    border: 1px dashed #525d79;
    border-radius: 14px;
    padding: 12px;
}

/* Feature cards */

.feature-card {
    background: #141a28;
    border: 1px solid #283047;
    padding: 20px;
    border-radius: 15px;
    min-height: 120px;
}

.feature-title {
    color: #e8eaff;
    font-weight: 700;
    font-size: 15px;
}

.feature-description {
    color: #929bb0;
    font-size: 13px;
    margin-top: 8px;
    line-height: 1.6;
}

/* Status */

.status-pill {
    display: inline-block;
    background: #12352b;
    border: 1px solid #1f654a;
    color: #65e6ac;
    padding: 6px 12px;
    border-radius: 30px;
    font-size: 12px;
    font-weight: 600;
}

/* Divider */

hr {
    border-color: #252b3b;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# 3. SESSION STATE
# ==================================================

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

if "kb_initialized" not in st.session_state:
    st.session_state.kb_initialized = False

if "kb_error" not in st.session_state:
    st.session_state.kb_error = None

if "upload_signature" not in st.session_state:
    st.session_state.upload_signature = None

if "pending_question" not in st.session_state:
    st.session_state.pending_question = None


# ==================================================
# 4. SIDEBAR
# ==================================================

with st.sidebar:

    # Application logo and name
    st.html("""
    <div class="sidebar-brand">
        <span class="brand-icon">✦</span>
        OnboardAI
    </div>

    <div class="sidebar-subtitle">
        Your intelligent employee companion
    </div>
    """)

    st.divider()

    # Upload section
    st.markdown(
        '<div class="section-heading">Upload documents</div>',
        unsafe_allow_html=True
    )

    uploaded_files = st.file_uploader(
        "Upload HR documents",
        type=[
            "pdf", "docx", "txt", "md", "log",
            "csv", "xlsx", "pptx", "html", "htm",
            "json", "xml", "yaml", "yml",
            "py", "js", "ts", "jsx", "tsx",
            "java", "c", "cpp", "h", "css",
            "sql", "sh", "go", "rs", "ipynb"
        ],
        accept_multiple_files=True,
        label_visibility="collapsed"
    )

    st.caption(
        "Upload company policies, employee handbooks, "
        "guidelines and other HR documents."
    )

    st.divider()

    # New conversation
    if st.button(
        "＋ New conversation",
        use_container_width=True
    ):

        st.session_state.chat_history = []
        st.rerun()

    st.markdown("<br>", unsafe_allow_html=True)

    # Technology information
    st.markdown("**POWERED BY**")

    st.html("""
    <div style="
        color:#aeb7cc;
        font-size:13px;
        line-height:2.2;
    ">
        ✦ Google Gemini<br>
        ◈ Hugging Face Embeddings<br>
        ▦ FAISS Vector Database
    </div>
    """)


# ==================================================
# 5. FILE SIGNATURE
# ==================================================

def get_upload_signature(files):

    if not files:
        return ""

    hasher = hashlib.sha256()

    for file in files:
        hasher.update(file.name.encode("utf-8"))
        hasher.update(file.getvalue())

    return hasher.hexdigest()


upload_signature = get_upload_signature(uploaded_files)


# ==================================================
# 6. INITIALIZE KNOWLEDGE BASE
# ==================================================

if not st.session_state.kb_initialized:

    try:

        existing_vectorstore = load_vectorstore()

        # Build from GitHub if no existing index
        # or rebuild when files have been uploaded
        if existing_vectorstore is None or uploaded_files:

            build_knowledge_base(
                uploaded_files=uploaded_files or []
            )

        st.session_state.upload_signature = upload_signature
        st.session_state.kb_error = None

    except Exception as error:

        st.session_state.kb_error = str(error)

    st.session_state.kb_initialized = True


# ==================================================
# 7. PROCESS NEW UPLOADED DOCUMENTS
# ==================================================

elif (
    uploaded_files
    and upload_signature != st.session_state.upload_signature
):

    try:

        build_knowledge_base(
            uploaded_files=uploaded_files
        )

        st.session_state.upload_signature = upload_signature
        st.session_state.kb_error = None

    except Exception as error:

        st.session_state.kb_error = str(error)


# ==================================================
# 8. MAIN HERO SECTION
# ==================================================

st.html("""
<div class="hero">

    <div class="hero-title">
        Your workplace, made simpler.
    </div>

    <div class="hero-description">
        Welcome to OnboardAI. Get instant answers about
        company policies, employee benefits, onboarding
        procedures and workplace guidelines.
    </div>

</div>
""")


# ==================================================
# 9. ERROR HANDLING
# ==================================================

if st.session_state.kb_error:

    st.error(
        "Unable to prepare the knowledge base. "
        "Please check your GitHub configuration and documents."
    )

    with st.expander("Technical details"):
        st.code(st.session_state.kb_error)


# ==================================================
# 10. SUGGESTED QUESTIONS
# ==================================================

if not st.session_state.chat_history:

    st.markdown(
        '<div class="section-heading">'
        'What would you like to know?'
        '</div>',
        unsafe_allow_html=True
    )

    col1, col2 = st.columns(2)

    with col1:

        if st.button(
            "📚 Learning and development",
            use_container_width=True
        ):

            st.session_state.pending_question = (
                "What learning and development benefits are available?"
            )

            st.rerun()

        if st.button(
            "🏖️ Leave policies",
            use_container_width=True
        ):

            st.session_state.pending_question = (
                "Explain the employee leave policies."
            )

            st.rerun()

    with col2:

        if st.button(
            "👋 Employee onboarding",
            use_container_width=True
        ):

            st.session_state.pending_question = (
                "Explain the employee onboarding process."
            )

            st.rerun()

        if st.button(
            "💼 Employee benefits",
            use_container_width=True
        ):

            st.session_state.pending_question = (
                "What employee benefits are available?"
            )

            st.rerun()


    # Feature cards
    st.markdown("<br>", unsafe_allow_html=True)

    card1, card2 = st.columns(2)

    with card1:

        st.html("""
        <div class="feature-card">
            <div class="feature-title">
                ✦ Intelligent answers
            </div>
            <div class="feature-description">
                Ask questions in natural language and
                get answers from your company documents.
            </div>
        </div>
        """)

    with card2:

        st.html("""
        <div class="feature-card">
            <div class="feature-title">
                ◈ Reliable information
            </div>
            <div class="feature-description">
                Explore answers with references to
                the original knowledge sources.
            </div>
        </div>
        """)


# ==================================================
# 11. DISPLAY SOURCE REFERENCES
# ==================================================

def display_sources(sources):

    if not sources:
        return

    with st.expander("📎 View answer sources"):

        for source in sources:

            st.markdown(
                f"**{source.get('source', 'Unknown source')}**"
            )

            st.caption(
                f"Source type: {source.get('type', 'Unknown')}"
            )

            for field in ["page", "slide", "sheet", "row"]:

                if source.get(field) is not None:

                    st.caption(
                        f"{field.capitalize()}: {source[field]}"
                    )

            st.divider()


# ==================================================
# 12. DISPLAY CHAT HISTORY
# ==================================================

for message in st.session_state.chat_history:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])

        if message["role"] == "assistant":

            display_sources(
                message.get("sources", [])
            )


# ==================================================
# 13. CHAT INPUT
# ==================================================

question = st.chat_input(
    "Message OnboardAI..."
)

if st.session_state.pending_question:

    question = st.session_state.pending_question
    st.session_state.pending_question = None


# ==================================================
# 14. GENERATE ANSWER
# ==================================================

if question:

    st.session_state.chat_history.append({
        "role": "user",
        "content": question
    })

    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):

        if st.session_state.kb_error:

            answer = (
                "I couldn't access the knowledge base. "
                "Please check the repository and uploaded documents."
            )

            sources = []

            st.error(answer)

        else:

            try:

                with st.spinner("Finding relevant information..."):

                    previous_history = (
                        st.session_state.chat_history[:-1]
                    )

                    answer, sources = get_response(
                        question=question,
                        chat_history=previous_history
                    )

                st.markdown(answer)

                display_sources(sources)

            except Exception as error:

                answer = (
                    "Unable to generate an answer. "
                    "Please try again."
                )

                sources = []

                st.error(answer)

                with st.expander("Technical details"):
                    st.code(str(error))

    st.session_state.chat_history.append({
        "role": "assistant",
        "content": answer,
        "sources": sources
    })
