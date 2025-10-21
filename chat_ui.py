from pydantic_ai import Agent
from httpx import AsyncClient
import streamlit as st
import asyncio
import os

from agent import agent, AgentDeps
from clients import get_agent_clients, get_mem0_client

# Import all the message part classes from Pydantic AI
from pydantic_ai.messages import (
    ModelMessage, ModelRequest, ModelResponse, TextPart,
    UserPromptPart, PartDeltaEvent, PartStartEvent, TextPartDelta
)

st.set_page_config(page_title="Python AI Agent - Cloud Stack", page_icon="🤖")

# -----------------------------------------------------------------------------
# Configuration

DEBUG_MODE = st.query_params.get("debug", "false").lower() == "true"

SUGGESTIONS = {
    ":blue[:material/folder:] Mes documents": (
        "Liste tous les documents disponibles dans la base de connaissances"
    ),
    ":green[:material/search:] AI News du jour": (
        "Recherche les dernières actualités d'aujourd'hui sur les modèles d'IA, les entreprises tech IA (OpenAI, Anthropic, Google, Meta, etc.) et fais un récap des news importantes"
    ),
    ":orange[:material/lightbulb:] Idée de projet IA": (
        "Génère une idée de projet d'agent IA innovant basé sur les tendances actuelles, avec un cas d'usage concret et les outils recommandés"
    ),
}

# -----------------------------------------------------------------------------
# Cached resources

@st.cache_resource
def get_agent_deps():
    return get_agent_clients()

@st.cache_resource
def initialize_mem0():
    return get_mem0_client()


def display_message_part(part):
    """
    Display a single part of a message in the Streamlit UI.
    """
    # User messages
    if part.part_kind == 'user-prompt' and part.content:
        with st.chat_message("user"):
            st.markdown(part.content)
    # AI messages
    elif part.part_kind == 'text' and part.content:
        with st.chat_message("assistant", avatar="https://api.iconify.design/fluent-emoji:robot.svg"):
            st.markdown(part.content)


async def run_agent_with_streaming(user_input):
    """Run the agent and stream the response."""
    # Retrieve relevant memories with Mem0
    memory = initialize_mem0()
    relevant_memories = memory.search(query=user_input, user_id="streamlit_user", limit=3)
    memories_str = "\n".join(f"- {entry['memory']}" for entry in relevant_memories["results"])

    # Set up the dependencies for the agent
    embedding_client, supabase = get_agent_deps()

    async with AsyncClient() as http_client:
        agent_deps = AgentDeps(
            embedding_client=embedding_client,
            supabase=supabase,
            http_client=http_client,
            brave_api_key=os.getenv("BRAVE_API_KEY", ""),
            searxng_base_url=os.getenv("SEARXNG_BASE_URL", ""),
            memories=memories_str
        )

        async with agent.run_mcp_servers():
            async with agent.iter(user_input, deps=agent_deps, message_history=st.session_state.messages) as run:
                async for node in run:
                    if Agent.is_model_request_node(node):
                        # A model request node => We can stream tokens from the model's request
                        async with node.stream(run.ctx) as request_stream:
                            async for event in request_stream:
                                if isinstance(event, PartStartEvent) and event.part.part_kind == 'text':
                                    yield event.part.content
                                elif isinstance(event, PartDeltaEvent) and isinstance(event.delta, TextPartDelta):
                                    delta = event.delta.content_delta
                                    yield delta

    # Add the new messages to the chat history (including tool calls and responses)
    st.session_state.messages.extend(run.result.new_messages())

    # Update memories based on the last user message
    memory_messages = [
        {"role": "user", "content": user_input},
    ]
    memory.add(memory_messages, user_id="streamlit_user")


@st.dialog("À propos de cet Agent IA")
def show_disclaimer_dialog():
    st.markdown("""
    ### 🤖 Interface de Test - Agent IA

    Bienvenue dans cette interface de démonstration construite avec [Streamlit](https://streamlit.io/) !

    **Cette interface vous permet de :**
    - 💬 Tester visuellement votre agent IA en temps réel
    - 🔍 Interagir avec les capacités RAG (recherche dans vos documents)
    - 🌐 Effectuer des recherches web et analyser des données
    - 🧠 Bénéficier d'une mémoire conversationnelle à long terme

    **Pourquoi Streamlit ?**
    Streamlit offre une façon **simple et rapide** de prototyper et tester des interfaces d'agents IA
    sans avoir à construire un frontend complet. Parfait pour la phase de développement et de démonstration !

    **Envie d'aller plus loin ?**
    Cette interface est un point de départ. Pour des interfaces plus avancées, vous pouvez envisager :
    - ⚛️ Des frameworks frontend comme **React**, **Next.js** ou **Vue.js**
    - 🎨 Des bibliothèques UI modernes pour un design plus personnalisé
    """
    )


# -----------------------------------------------------------------------------
# Main UI Function

async def main():

    # Robot emoji with pulse animation + Custom input styling
    st.html("""
        <style>
            @keyframes pulse {
                0%, 100% { transform: scale(1); }
                50% { transform: scale(1.1); }
            }
            .icon-container {
                display: flex;
                justify-content: center;
                padding: 20px;
            }
            .icon-animated {
                font-size: 60px;
                animation: pulse 1.5s ease-in-out infinite;
            }
        </style>
        <div class="icon-container">
            <div class="icon-animated">🤖</div>
        </div>
    """)

    # Create title with restart button in columns
    col1, col2 = st.columns([6, 1])
    with col1:
        st.title("Python AI Agent - Cloud")

    # Check for initial interactions
    user_just_asked_initial_question = (
        "initial_question" in st.session_state and st.session_state.initial_question
    )

    user_just_clicked_suggestion = (
        "selected_suggestion" in st.session_state and st.session_state.selected_suggestion
    )

    user_first_interaction = (
        user_just_asked_initial_question or user_just_clicked_suggestion
    )

    has_message_history = (
        "messages" in st.session_state and len(st.session_state.messages) > 0
    )

    # Show welcome screen when no conversation yet
    if not user_first_interaction and not has_message_history:
        st.session_state.messages = []

        st.chat_input("What do you want to do today?", key="initial_question")

        st.pills(
            label="Examples",
            label_visibility="collapsed",
            options=SUGGESTIONS.keys(),
            key="selected_suggestion",
        )

        st.button(
            "ℹ️ À propos de cet Agent IA",
            type="secondary",
            on_click=show_disclaimer_dialog,
        )

        st.stop()

    # Add restart button in the column
    with col2:
        def clear_conversation():
            st.session_state.messages = []
            # Remove widget keys from session state to avoid conflicts
            if "initial_question" in st.session_state:
                del st.session_state.initial_question
            if "selected_suggestion" in st.session_state:
                del st.session_state.selected_suggestion

        st.button(
            "🔄 Restart",
            on_click=clear_conversation,
            use_container_width=True,
        )

    # Show chat input at the bottom when a question has been asked
    user_input = st.chat_input("Ask a follow-up...")

    if not user_input:
        if user_just_asked_initial_question:
            user_input = st.session_state.initial_question
        if user_just_clicked_suggestion:
            user_input = SUGGESTIONS[st.session_state.selected_suggestion]

    # Display all messages from the conversation history
    for msg in st.session_state.messages:
        if isinstance(msg, ModelRequest) or isinstance(msg, ModelResponse):
            for part in msg.parts:
                display_message_part(part)

    # Process new user input
    if user_input:
        # Display user prompt in the UI
        with st.chat_message("user"):
            st.markdown(user_input)

        # Display the assistant's response while streaming
        with st.chat_message("assistant", avatar="https://api.iconify.design/fluent-emoji:robot.svg"):
            # Create a placeholder for the streaming text
            message_placeholder = st.empty()
            full_response = ""

            try:
                # Stream the agent's response
                generator = run_agent_with_streaming(user_input)
                async for message in generator:
                    full_response += message
                    message_placeholder.markdown(full_response + "▌")

                # Final response without the cursor
                message_placeholder.markdown(full_response)

            except Exception as e:
                # Handle errors gracefully
                error_message = str(e)
                if "APIError" in str(type(e).__name__):
                    message_placeholder.error(
                        "🔴 The AI service encountered an error. This is usually temporary. "
                        "Please try again in a moment."
                    )
                elif "rate_limit" in error_message.lower():
                    message_placeholder.error(
                        "⏸️ Rate limit reached. Please wait a moment before trying again."
                    )
                else:
                    message_placeholder.error(
                        f"❌ An error occurred: {error_message}\n\n"
                        "Please try rephrasing your question or try again later."
                    )

                # Log the full error for debugging
                if DEBUG_MODE:
                    st.exception(e)


if __name__ == "__main__":
    asyncio.run(main())
