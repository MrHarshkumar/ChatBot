
import streamlit as st
import sqlite3
import uuid

from langchain_core.messages import HumanMessage, AIMessageChunk
from chatbot_backend import workflow


# --------------------------------
# 1. DATABASE FUNCTIONS
# --------------------------------

def init_chat_db():
    conn = sqlite3.connect("chat_history.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chats (
            thread_id TEXT PRIMARY KEY,
            title TEXT
        )
    """)

    conn.commit()
    conn.close()


def create_chat(thread_id, title):
    conn = sqlite3.connect("chat_history.db")
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO chats (thread_id, title) VALUES (?, ?)",
        (thread_id, title)
    )

    conn.commit()
    conn.close()


def get_all_chats():
    conn = sqlite3.connect("chat_history.db")
    cursor = conn.cursor()

    cursor.execute(
        "SELECT thread_id, title FROM chats ORDER BY rowid DESC"
    )

    chats = cursor.fetchall()
    conn.close()

    return chats


def update_chat_title(thread_id, title):
    conn = sqlite3.connect("chat_history.db")
    cursor = conn.cursor()

    cursor.execute(
        "UPDATE chats SET title = ? WHERE thread_id = ?",
        (title, thread_id)
    )

    conn.commit()
    conn.close()


# --------------------------------
# 2. INITIALIZE DATABASE
# --------------------------------

init_chat_db()


# --------------------------------
# 3. STREAMLIT CONFIGURATION
# --------------------------------

st.set_page_config(
    page_title="AI Chatbot",
    page_icon="💬",
    layout="wide"
)

st.title("💬 My AI Chatbot")
st.caption("Chatbot powered by LangGraph, Groq and SQLite")


# --------------------------------
# 4. INITIALIZE CHAT SESSION
# --------------------------------

if "current_thread_id" not in st.session_state:

    chats = get_all_chats()

    if chats:
        # Load existing conversations
        st.session_state.current_thread_id = chats[0][0]

    else:
        # Create first conversation
        first_thread_id = str(uuid.uuid4())

        create_chat(first_thread_id, "New Chat")

        st.session_state.current_thread_id = first_thread_id


# --------------------------------
# 5. SIDEBAR - CHAT HISTORY
# --------------------------------

with st.sidebar:

    st.title("💬 Chat History")

    if st.button("➕ New Chat", use_container_width=True):

        new_thread_id = str(uuid.uuid4())

        create_chat(new_thread_id, "New Chat")

        st.session_state.current_thread_id = new_thread_id

        st.rerun()

    st.divider()

    st.subheader("Previous Conversations")

    # Fetch conversations from SQLite
    chats = get_all_chats()

    for thread_id, title in chats:

        if thread_id == st.session_state.current_thread_id:
            button_label = f"🟢 {title}"
            button_type = "primary"

        else:
            button_label = f"💬 {title}"
            button_type = "secondary"

        if st.button(
            button_label,
            key=f"chat_{thread_id}",
            use_container_width=True,
            type=button_type
        ):

            st.session_state.current_thread_id = thread_id

            st.rerun()


# --------------------------------
# 6. GET CURRENT THREAD
# --------------------------------

current_thread_id = st.session_state.current_thread_id

config = {
    "configurable": {
        "thread_id": current_thread_id
    }
}


# --------------------------------
# 7. LOAD PREVIOUS MESSAGES
# --------------------------------

state = workflow.get_state(config)

messages = (
    state.values.get("messages", [])
    if state and state.values
    else []
)


# --------------------------------
# 8. DISPLAY CHAT HISTORY
# --------------------------------

for msg in messages:

    if msg.type == "human":

        with st.chat_message("user"):
            st.write(msg.content)

    elif msg.type == "ai":

        with st.chat_message("assistant"):
            st.write(msg.content)


# --------------------------------
# 9. USER INPUT AND STREAMING
# --------------------------------

user_input = st.chat_input("Ask me anything...")

if user_input:

    # Generate chat title from first message
    chats = get_all_chats()

    current_title = next(
        (title for tid, title in chats if tid == current_thread_id),
        "New Chat"
    )

    if current_title == "New Chat":

        new_title = (
            user_input[:30] + "..."
            if len(user_input) > 30
            else user_input
        )

        update_chat_title(current_thread_id, new_title)

    # Display user message
    with st.chat_message("user"):
        st.write(user_input)

    # Generate assistant response
    with st.chat_message("assistant"):

        response_placeholder = st.empty()

        full_response = ""

        for chunk, metadata in workflow.stream(
            {
                "messages": [
                    HumanMessage(content=user_input)
                ]
            },
            config=config,
            stream_mode="messages"
        ):

            if isinstance(chunk, AIMessageChunk):

                if isinstance(chunk.content, str):

                    full_response += chunk.content

                    response_placeholder.markdown(full_response)
