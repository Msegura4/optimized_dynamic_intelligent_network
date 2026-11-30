from pathlib import Path

import streamlit as st

from chat_session import ChatSession, INTERFACE_MODE_TEXT, INTERFACE_MODE_VOICE
from conversation_store import ConversationStore
from history_page import HistoryPage
from llm_agent import ConversationAgent
from voice_orb import VoiceOrb, VoiceResponse


STYLES_PATH = Path(__file__).parent / "static" / "styles.css"
IMAGE_FILE_TYPES = ["jpg", "jpeg", "png"]
EMPTY_TRANSCRIPTION_MESSAGE = "Je n'ai rien entendu, peux-tu répéter ?"

MODE_SWITCH_BUTTONS = {
    INTERFACE_MODE_VOICE: ("Mode texte", ":material/keyboard:"),
    INTERFACE_MODE_TEXT: ("Mode vocal", ":material/mic:"),
}


class UserInterface:
    def __init__(self):
        st.set_page_config(page_title="ODIN", layout="centered")
        self.apply_global_styles()
        self.chat_session = self.get_persistent_object("chat_session", ChatSession)
        self.conversation_agent_object = self.get_persistent_object(
            "conversation_agent_object", ConversationAgent
        )
        self.conversation_store = ConversationStore()
        self.history_page = HistoryPage(self.conversation_store, self.chat_session)

    @staticmethod
    def apply_global_styles():
        styles = STYLES_PATH.read_text(encoding="utf-8")
        st.html(f"<style>{styles}</style>")

    @staticmethod
    def get_persistent_object(session_key, create_object):
        if session_key not in st.session_state:
            st.session_state[session_key] = create_object()

        return st.session_state[session_key]

    @staticmethod
    def display_message(message):
        with st.chat_message(message.role):
            if message.text:
                st.markdown(message.text)
            if message.image_bytes:
                st.image(message.image_bytes, width=150)

    def show_discussion_history(self):
        conversation_id = self.chat_session.active_conversation_id
        if conversation_id is None:
            return

        for message in self.conversation_store.get_messages(conversation_id):
            self.display_message(message)

    def display_top_bar(self):
        with st.container(
            horizontal=True, horizontal_alignment="distribute", key="top_bar"
        ):
            if st.button(
                "Conversations", icon=":material/history:", key="history_button"
            ):
                self.chat_session.open_history()
                st.rerun()

            label, icon = MODE_SWITCH_BUTTONS[self.chat_session.interface_mode]
            if st.button(label, icon=icon, key="switch_mode_button"):
                self.chat_session.switch_interface_mode()
                st.rerun()

    def ask_assistant(self, user_text, image_bytes):
        conversation_id = self.chat_session.active_conversation_id
        if conversation_id is None:
            conversation_id = self.conversation_store.create_conversation(user_text)
            self.chat_session.active_conversation_id = conversation_id

        self.conversation_store.add_message(
            conversation_id, "user", user_text, image_bytes
        )
        context_messages = self.conversation_store.get_context_messages(
            conversation_id
        )
        response_text = self.conversation_agent_object.ask_llm(context_messages)
        self.conversation_store.add_message(
            conversation_id, "assistant", response_text
        )

        return response_text

    def answer_recording(self, recording):
        user_text = self.conversation_agent_object.transcribe(
            recording.audio_bytes, recording.audio_file_name
        )
        if not user_text.strip():
            return VoiceResponse(
                recording.recording_id, EMPTY_TRANSCRIPTION_MESSAGE, b""
            )

        response_text = self.ask_assistant(user_text, recording.image_bytes)
        response_audio = self.conversation_agent_object.synthesize_speech(
            response_text
        )

        return VoiceResponse(recording.recording_id, response_text, response_audio)

    def run_voice_mode(self):
        recording = VoiceOrb.render(self.chat_session.voice_response)

        if (
            recording
            and recording.recording_id != self.chat_session.last_recording_id
        ):
            self.chat_session.last_recording_id = recording.recording_id
            self.chat_session.voice_response = self.answer_recording(recording)
            st.rerun()

    def answer_text_interaction(self, user_interaction):
        image = (
            user_interaction.files[0].getvalue() if user_interaction.files else None
        )

        with st.chat_message("user"):
            st.markdown(user_interaction.text)
        with st.spinner("ODIN réfléchit…"):
            self.ask_assistant(user_interaction.text, image)

    def run_text_mode(self):
        self.show_discussion_history()

        user_interaction = st.chat_input(
            "ODIN pour te servir, dis moi ce dont tu as besoin ?",
            accept_file=True,
            file_type=IMAGE_FILE_TYPES,
        )

        if user_interaction:
            self.answer_text_interaction(user_interaction)
            st.rerun()

    def run(self):
        if self.chat_session.is_history_open:
            self.history_page.render()
            return

        self.display_top_bar()

        if self.chat_session.interface_mode == INTERFACE_MODE_VOICE:
            self.run_voice_mode()
        else:
            self.run_text_mode()


if __name__ == "__main__":
    user_interface_object = UserInterface()
    user_interface_object.run()
