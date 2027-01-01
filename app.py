"""DocQuery — local Streamlit interface. Application logic is in core/services."""
import streamlit as st

from config import HISTORY_MESSAGES, MAX_QUESTION_CHARS, load_settings
from core.errors import AppError
from core.runtime import create_runtime

st.set_page_config(page_title="DocQuery", page_icon="📚", layout="centered")
st.title("DocQuery")
st.caption("Ask questions about your documents.")

try:
    settings = load_settings()
    if "runtime" not in st.session_state:
        st.session_state.runtime = create_runtime(settings)
except (ValueError, AppError) as exc:
    st.error(str(exc))
    st.info("Check your .env file and Supabase/Gemini credentials.")
    st.stop()
except ImportError:
    st.error("Install dependencies with python -m pip install -r requirements.txt.")
    st.stop()

runtime = st.session_state.runtime
for key, default in {
    "messages": [], "documents": None, "notices": [], "upload_version": 0,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default


def refresh_documents():
    try:
        st.session_state.documents = runtime.documents.list()
        return None
    except AppError as exc:
        st.session_state.documents = None
        return str(exc)


def render_reply(reply):
    # Markdown supports headings, tables, lists, code blocks and inline [n] citations.
    st.markdown(reply["answer"], unsafe_allow_html=False)

    sources = reply["sources"]
    cited = reply["cited"]
    if cited:
        st.caption("References")
        # Keep cited document names immediately visible in the chat, without a click.
        for number in cited:
            st.text(f"[{number}] {sources[number - 1]['title']}")
    elif sources:
        st.caption("The model did not output a valid inline citation. Inspect the retrieved sources.")

    if reply["invalid_citations"]:
        st.warning(f"Unknown citation number(s): {reply['invalid_citations']}. Inspect the evidence.")

    if sources:
        with st.expander(f"Retrieved sources ({len(sources)})"):
            for i, source in enumerate(sources, start=1):
                marker = "Cited" if i in cited else "Retrieved, not cited"
                st.text(f"[{i}] {source['title']} — {marker}")
                score = source.get("similarity")
                if isinstance(score, (int, float)):
                    st.caption(f"Cosine similarity: {score:.4f}")
                # Preserve source contents as text (rather than rendering document instructions/HTML).
                st.text(source["content"])
                if i < len(sources):
                    st.divider()
    else:
        st.caption("No supporting chunks retrieved.")

    usage = reply.get("usage")
    if usage is not None:
        def token(key):
            value = usage.get(key)
            return value if value is not None else "—"
        st.caption(
            f"Generation tokens · Input: {token('input_tokens')} | "
            f"Output: {token('output_tokens')} | Total: {token('total_tokens')}"
        )
    else:
        st.caption("Generation token usage unavailable or no generation performed.")

    details = [reply["model"], f"Response time: {reply['elapsed_seconds']:.2f}s"]
    if reply.get("generation_api"):
        details.append(reply["generation_api"])
    st.caption(" · ".join(details))
    if reply.get("generation_warning"):
        st.warning(reply["generation_warning"])

    with st.expander("Retrieval diagnostics"):
        st.text(f"Search query: {reply['retrieval_query']}")
        st.write({name: f"{value:.2f} ms" for name, value in reply["timings_ms"].items()})
        if reply.get("rewrite_usage") is not None:
            st.caption(f"Query rewrite tokens: {reply['rewrite_usage']}")
        st.caption("Token counts exclude embeddings. Citation numbers link to retrieved passages; factual citation support is not automatically verified.")


with st.sidebar:
    st.header("Documents")
    if st.session_state.documents is None:
        error = refresh_documents()
        if error:
            st.error(error)

    uploaded_files = st.file_uploader(
        "Upload documents", type=["txt", "md"], accept_multiple_files=True,
        key=f"uploader_{st.session_state.upload_version}",
        help="UTF-8 text or Markdown. Up to 128 KiB per file.",
    )
    if st.button("Index documents", disabled=not uploaded_files or st.session_state.documents is None,
                 use_container_width=True):
        notices = []
        known = {doc["title"] for doc in st.session_state.documents}
        with st.spinner("Chunking and embedding..."):
            for file in uploaded_files:
                if file.name in known:
                    notices.append(("warning", f"{file.name}: title already indexed; skipped."))
                    continue
                try:
                    result = runtime.documents.upload(file.name, file.getvalue())
                    known.add(file.name)
                    notices.append(("success", f"{file.name}: indexed {result['chunks']} chunks."))
                except AppError as exc:
                    notices.append(("error", f"{file.name}: {exc}"))
                    # Uncertain write state: refresh the list before proceeding.
                    break
            error = refresh_documents()
            if error:
                notices.append(("error", error))
        st.session_state.notices = notices
        st.session_state.upload_version += 1
        st.rerun()

    for level, notice in st.session_state.notices:
        getattr(st, level)(notice)
    st.session_state.notices = []

    if st.button("Refresh documents", use_container_width=True):
        error = refresh_documents()
        if error:
            st.error(error)

    docs = st.session_state.documents
    if docs is not None:
        st.caption(f"{len(docs)} documents · {sum(doc['chunks'] for doc in docs)} chunks")
        for doc in docs:
            st.text(f"{doc['title']} ({doc['chunks']})")
        if docs and settings.enable_document_deletion:
            by_id = {doc["id"]: doc for doc in docs}
            target = st.selectbox(
                "Remove document", list(by_id),
                format_func=lambda doc_id: by_id[doc_id]["title"],
            )
            confirmed = st.checkbox(
                "Permanently remove this document and its chunks; clear current chat.",
                key=f"delete_confirm_{target}",
            )
            if st.button("Delete selected document", disabled=not confirmed, use_container_width=True):
                try:
                    runtime.documents.delete(target)
                    st.session_state.messages = []
                    error = refresh_documents()
                    st.session_state.notices = [("success", "Document and chunks deleted.")]
                    if error:
                        st.session_state.notices.append(("error", error))
                    st.rerun()
                except AppError as exc:
                    st.error(str(exc))
        elif docs:
            st.caption("Deletion disabled.")

    st.divider()
    st.header("Settings")
    providers = runtime.providers
    provider_id = st.selectbox("Provider", list(providers),
                               format_func=lambda key: providers[key].label)
    provider = providers[provider_id]
    model = st.selectbox("Model", provider.models, key=f"model_{provider_id}")

    override = st.toggle("Custom temperature", value=False,
                         disabled=not provider.supports_temperature,
                         key=f"override_{provider_id}")
    temperature = None
    if override and provider.supports_temperature:
        temperature = st.slider("Temperature", 0.0, 2.0, 1.0, 0.1,
                                key=f"temp_{provider_id}")
        if provider_id == "gemini":
            st.caption("Experimental: uses GenerateContent instead of Interactions.")
    else:
        st.caption("Temperature: provider default")

    memory = st.toggle("Conversation memory", value=False,
                       help="Rewrites a follow-up into a standalone retrieval question. Adds a model call.")
    if st.button("Clear chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        if message["role"] == "assistant":
            render_reply(message["reply"])
        else:
            st.markdown(message["content"], unsafe_allow_html=False)

prompt = st.chat_input("Ask your documents...", max_chars=MAX_QUESTION_CHARS)
if prompt and prompt.strip():
    question = prompt.strip()
    history = [
        {"role": item["role"], "content": item["content"]}
        for item in st.session_state.messages[-HISTORY_MESSAGES:]
    ] if memory else []

    with st.chat_message("user"):
        st.markdown(question, unsafe_allow_html=False)
    with st.chat_message("assistant"):
        try:
            with st.spinner("Retrieving and generating..."):
                reply = runtime.rag.ask(question, provider_id, model, temperature, history)
            st.session_state.messages.extend([
                {"role": "user", "content": question},
                {"role": "assistant", "content": reply["answer"], "reply": reply},
            ])
            render_reply(reply)
        except AppError as exc:
            st.error(str(exc))
