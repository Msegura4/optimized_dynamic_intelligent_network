import base64
from dataclasses import dataclass
from pathlib import Path

import streamlit.components.v1 as components


COMPONENT_DIRECTORY = Path(__file__).parent / "frontend" / "voice_orb"
AUDIO_EXTENSIONS = {
    "audio/webm": "webm",
    "audio/ogg": "ogg",
    "audio/mp4": "mp4",
    "audio/mpeg": "mp3",
    "audio/wav": "wav",
}
DEFAULT_AUDIO_EXTENSION = "webm"

VOICE_ORB_COMPONENT = components.declare_component(
    "odin_voice_orb", path=str(COMPONENT_DIRECTORY)
)


@dataclass
class VoiceRecording:
    recording_id: int
    audio_bytes: bytes
    audio_file_name: str
    image_bytes: bytes | None

    @classmethod
    def from_component_value(cls, component_value):
        mime_type = component_value["mime_type"].split(";")[0]
        audio_extension = AUDIO_EXTENSIONS.get(mime_type, DEFAULT_AUDIO_EXTENSION)
        image_base64 = component_value.get("image_base64")

        return cls(
            recording_id=component_value["id"],
            audio_bytes=base64.b64decode(component_value["audio_base64"]),
            audio_file_name=f"audio.{audio_extension}",
            image_bytes=base64.b64decode(image_base64) if image_base64 else None,
        )


@dataclass
class VoiceResponse:
    response_id: int
    text: str
    audio_bytes: bytes


class VoiceOrb:
    @staticmethod
    def render(voice_response=None):
        component_value = VOICE_ORB_COMPONENT(
            response_id=voice_response.response_id if voice_response else None,
            response_text=voice_response.text if voice_response else "",
            response_audio_base64=(
                base64.b64encode(voice_response.audio_bytes).decode("utf-8")
                if voice_response
                else ""
            ),
            key="voice_orb",
            default=None,
        )

        if component_value is None:
            return None

        return VoiceRecording.from_component_value(component_value)
