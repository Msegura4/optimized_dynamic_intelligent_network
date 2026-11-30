from groq import Groq
from dotenv import load_dotenv
import os
import edge_tts


class ConversationAgent:
    def __init__(self):
        load_dotenv()
        self.groq_client = Groq(api_key=os.environ["GROQ_KEY"])
        self.voice = "fr-FR-DeniseNeural"
        self.system_message = {
            "role": "system",
            "content": self.read_file(file_path="./context.txt")
        }


    @staticmethod
    def read_file(file_path):
        with open(file_path, "r") as file:
            return file.read()


    def transcribe(self, audio_interaction, audio_file_name="audio.wav"):

        transcription = self.groq_client.audio.transcriptions.create(
            file=(audio_file_name, audio_interaction),
            model="whisper-large-v3-turbo",
            response_format="verbose_json",
            timestamp_granularities = ["word", "segment"], 
            temperature=0.0
        )

        return transcription.text

    def synthesize_speech(self, text_to_read):
        speech_stream = edge_tts.Communicate(text_to_read, self.voice)
        audio_bytes = b""
        for stream_chunk in speech_stream.stream_sync():
            if stream_chunk["type"] == "audio":
                audio_bytes += stream_chunk["data"]

        return audio_bytes




    def ask_llm(self, context_messages):

        return self.groq_client.chat.completions.create(
            messages=[self.system_message] + context_messages,
            model="qwen/qwen3.8-27b",
            include_reasoning=False,
        ).choices[0].message.content
