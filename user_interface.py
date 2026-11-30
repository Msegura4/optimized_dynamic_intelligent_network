import base64
from pathlib import Path

import streamlit as st

from llm_agent import ConversationAgent
from voice_orb import VoiceOrb, VoiceResponse


STYLES_PATH = Path(__file__).parent / "static" / "styles.css"
IMAGE_FILE_TYPES = ["jpg", "jpeg", "png"]
EMPTY_TRANSCRIPTION_MESSAGE = "Je n'ai rien entendu, peux-tu répéter ?"

INTERFACE_MODE_VOICE = "voice"
INTERFACE_MODE_TEXT = "text"
MODE_SWITCH_BUTTONS = {
    INTERFACE_MODE_VOICE: ("Mode texte", ":material/keyboard:", INTERFACE_MODE_TEXT),
    INTERFACE_MODE_TEXT: ("Mode vocal", ":material/mic:", INTERFACE_MODE_VOICE),
}


class UserInterface:
    def __init__(self):
        st.set_page_config(page_title="ODIN", layout="centered")
        self.apply_global_styles()
        self.initialize_session_state()
        self.conversation_agent_object = self.get_persistent_conversation_agent()

    @staticmethod
    def apply_global_styles():
        styles = STYLES_PATH.read_text(encoding="utf-8")
        st.html(f"<style>{styles}</style>")

    @staticmethod
    def initialize_session_state():
        st.session_state.setdefault("interface_mode", INTERFACE_MODE_VOICE)
        st.session_state.setdefault("last_recording_id", None)
        st.session_state.setdefault("voice_response", None)

    def get_persistent_conversation_agent(self):

        if "conversation_agent_object" not in st.session_state:
            st.session_state.conversation_agent_object = ConversationAgent()

        return st.session_state.conversation_agent_object

    @staticmethod
    def display_image(base64_image):
        image_bytes = base64.b64decode(base64_image.split(",", 1)[1])
        st.image(image_bytes, width=150)

    @staticmethod
    def display_message(message):
        with st.chat_message(message["role"]):
            for content in message["content"]:
                if content["type"] == "text":
                    st.markdown(content["text"])
                elif content["type"] == "image_url":
                    UserInterface.display_image(content["image_url"]["url"])

    def show_discussion_history(self):
        for message in self.conversation_agent_object.get_conversation_history():
            self.display_message(message)

    @staticmethod
    def display_mode_switch_button():
        label, icon, target_mode = MODE_SWITCH_BUTTONS[
            st.session_state.interface_mode
        ]

        if st.button(label, icon=icon, key="switch_mode_button"):
            st.session_state.interface_mode = target_mode
            st.session_state.voice_response = None
            st.rerun()

    def answer_recording(self, recording):
        user_text = self.conversation_agent_object.transcribe(
            recording.audio_bytes, recording.audio_file_name
        )
        if not user_text.strip():
            return VoiceResponse(
                recording.recording_id, EMPTY_TRANSCRIPTION_MESSAGE, b""
            )

        response_text = self.conversation_agent_object.ask_llm(
            user_text, recording.image_bytes
        )
        response_audio = self.conversation_agent_object.synthesize_speech(
            response_text
        )

        return VoiceResponse(recording.recording_id, response_text, response_audio)

    def run_voice_mode(self):
        recording = VoiceOrb.render(st.session_state.voice_response)

        if recording and recording.recording_id != st.session_state.last_recording_id:
            st.session_state.last_recording_id = recording.recording_id
            st.session_state.voice_response = self.answer_recording(recording)
            st.rerun()

    def answer_text_interaction(self, user_interaction):
        image = (
            user_interaction.files[0].getvalue() if user_interaction.files else None
        )

        with st.chat_message("user"):
            st.markdown(user_interaction.text)
        with st.spinner("ODIN réfléchit…"):
            self.conversation_agent_object.ask_llm(user_interaction.text, image)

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
        self.display_mode_switch_button()

        if st.session_state.interface_mode == INTERFACE_MODE_VOICE:
            self.run_voice_mode()
        else:
            self.run_text_mode()


if __name__ == "__main__":
    user_interface_object = UserInterface()
    user_interface_object.run()
