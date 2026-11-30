INTERFACE_MODE_VOICE = "voice"
INTERFACE_MODE_TEXT = "text"


class ChatSession:
    def __init__(self):
        self.interface_mode = INTERFACE_MODE_VOICE
        self.active_conversation_id = None
        self.is_history_open = False
        self.last_recording_id = None
        self.voice_response = None

    def switch_interface_mode(self):
        self.interface_mode = (
            INTERFACE_MODE_TEXT
            if self.interface_mode == INTERFACE_MODE_VOICE
            else INTERFACE_MODE_VOICE
        )
        self.voice_response = None

    def open_history(self):
        self.is_history_open = True
        self.voice_response = None

    def close_history(self):
        self.is_history_open = False

    def open_conversation(self, conversation_id):
        self.active_conversation_id = conversation_id
        self.interface_mode = INTERFACE_MODE_TEXT
        self.is_history_open = False
        self.voice_response = None

    def start_new_conversation(self):
        self.active_conversation_id = None
        self.is_history_open = False
        self.voice_response = None

    def forget_conversation(self, conversation_id):
        if self.active_conversation_id == conversation_id:
            self.active_conversation_id = None
