"use strict";

const STATES = { IDLE: "idle", LISTENING: "listening", PROCESSING: "processing", RESPONSE: "response" };

const STATUS_TEXT = {
  idle:       "",
  listening:  "Je t'écoute…",
  processing: "Je réfléchis…",
  response:   "",
};

class OdinApp {
  constructor() {
    this.canvas          = document.getElementById("orb-canvas");
    this.statusLabel     = document.getElementById("status-label");
    this.chatMessages    = document.getElementById("chat-messages");
    this.textInput       = document.getElementById("text-input");
    this.sendBtn         = document.getElementById("send-btn");
    this.micBtn          = document.getElementById("mic-btn");
    this.uploadBtn       = document.getElementById("upload-btn");
    this.uploadInput     = document.getElementById("upload-input");
    this.historyBtn      = document.getElementById("history-btn");
    this.historySidebar  = document.getElementById("history-sidebar");
    this.historyOverlay  = document.getElementById("history-overlay");
    this.historyClose    = document.getElementById("history-close");
    this.hsbList         = document.getElementById("hsb-list");
    this.toast           = document.getElementById("toast");

    this.screen           = document.querySelector('.screen');
    this.orbArea          = document.querySelector('.orb-area');

    this.orb              = new OrbRenderer(this.canvas);
    this.state            = STATES.IDLE;
    this.userId           = "default";
    this.recognition      = null;
    this._micStream       = null;
    this._micCtx          = null;
    this._gotResult       = false;
    this._voiceMode       = false;
    this._conversationMode = false;

    this._bindEvents();
    this._setState(STATES.IDLE);
  }

  _bindEvents() {
    this.textInput.addEventListener("keydown", (event) => {
      if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        this._sendText();
      }
    });
    this.sendBtn.addEventListener("click",      () => this._sendText());
    this.micBtn.addEventListener("click",       () => this._handleMicClick());
    this.uploadBtn.addEventListener("click",    () => this.uploadInput.click());
    this.uploadInput.addEventListener("change", () => this._handleUpload());
    this.historyBtn.addEventListener("click",   () => this._openHistory());
    this.historyClose.addEventListener("click", () => this._closeHistory());
    this.historyOverlay.addEventListener("click", () => this._closeHistory());
  }

  _setState(state) {
    this.state        = state;
    this.orb.mode     = state;
    this.statusLabel.textContent = STATUS_TEXT[state];

    const busy = state === STATES.PROCESSING;
    this.textInput.disabled = busy;
    this.sendBtn.disabled   = busy;

    if (state === STATES.LISTENING) {
      this.micBtn.classList.add("mic-active");
    } else {
      this.micBtn.classList.remove("mic-active");
    }
  }

  _sendText() {
    const question = this.textInput.value.trim();
    if (!question || this.state === STATES.PROCESSING) return;
    this.textInput.value = "";
    this._voiceMode = false;
    this._handleQuestion(question);
  }

  _handleMicClick() {
    if      (this.state === STATES.IDLE)      this._startListening();
    else if (this.state === STATES.LISTENING) this._stopListeningByUser();
  }

  _startListening() {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) {
      this._showToast("Reconnaissance vocale non disponible sur ce navigateur");
      return;
    }

    this._gotResult  = false;
    this._voiceMode  = true;
    this.recognition = new SpeechRec();
    this.recognition.lang           = "fr-FR";
    this.recognition.continuous     = false;
    this.recognition.interimResults = false;

    this.recognition.onresult = (event) => {
      this._gotResult = true;
      this._handleQuestion(event.results[0][0].transcript);
    };

    this.recognition.onerror = () => this._setState(STATES.IDLE);

    this.recognition.onend = () => {
      if (this.state === STATES.LISTENING && !this._gotResult) {
        this._setState(STATES.IDLE);
      }
      this._releaseMic();
    };

    this.recognition.start();
    this._setState(STATES.LISTENING);

    navigator.mediaDevices.getUserMedia({ audio: true }).then(stream => {
      this._micStream = stream;
      this._micCtx    = new AudioContext();
      const analyser  = this._micCtx.createAnalyser();
      this._micCtx.createMediaStreamSource(stream).connect(analyser);
      const data = new Uint8Array(analyser.fftSize);
      this.orb.readMeasuredLevel = () => {
        analyser.getByteTimeDomainData(data);
        let sum = 0;
        for (const sample of data) { const centered = (sample - 128) / 128; sum += centered * centered; }
        return Math.min(1, Math.sqrt(sum / data.length) * 5);
      };
    }).catch(() => {});
  }

  _stopListeningByUser() {
    this.recognition?.stop();
  }

  _releaseMic() {
    this._micStream?.getTracks().forEach(track => track.stop());
    this._micCtx?.close();
    this._micStream = null;
    this._micCtx    = null;
    this.orb.readMeasuredLevel = () => 0;
  }

  _activateConversationMode() {
    if (this._conversationMode) return;
    this._conversationMode = true;
    this.orbArea.style.opacity = '0';
    setTimeout(() => {
      this.screen.classList.add('has-conversation');
      this.orbArea.style.opacity = '1';
    }, 230);
  }

  async _handleQuestion(question) {
    this._activateConversationMode();
    this._setState(STATES.PROCESSING);
    this._addBubble(question, "user");
    try {
      const response = await askQuestion(question, this.userId);
      this._addBubble(response, "odin");
      this._saveToHistory(question, response);
      if (this._voiceMode) {
        this._setState(STATES.RESPONSE);
        this._speak(response);
      } else {
        this._setState(STATES.IDLE);
      }
    } catch {
      this._showToast("Erreur de connexion au serveur");
      this._setState(STATES.IDLE);
    }
  }

  _addBubble(text, role) {
    const bubble = document.createElement("div");
    bubble.className = `bubble bubble-${role}`;
    bubble.textContent = text;
    this.chatMessages.appendChild(bubble);
    this.chatMessages.scrollTop = this.chatMessages.scrollHeight;
  }

  _speak(text) {
    if (!window.speechSynthesis) { this._setState(STATES.IDLE); return; }
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang  = "fr-FR";
    utterance.rate  = 1.05;
    utterance.onend = () => this._setState(STATES.IDLE);
    window.speechSynthesis.speak(utterance);
  }

  async _handleUpload() {
    const file = this.uploadInput.files[0];
    this.uploadInput.value = "";
    if (!file) return;
    this._showToast(`Import de ${file.name}…`);
    try {
      await uploadDocument(file, this.userId);
      this._showToast(`${file.name} importé`);
    } catch {
      this._showToast("Erreur lors de l'import");
    }
  }

  _openHistory() {
    this._renderHistorySidebar();
    this.historySidebar.classList.add("open");
    this.historyOverlay.classList.add("open");
  }

  _closeHistory() {
    this.historySidebar.classList.remove("open");
    this.historyOverlay.classList.remove("open");
  }

  _renderHistorySidebar() {
    const history = JSON.parse(localStorage.getItem("odin_history") || "[]");
    this.hsbList.innerHTML = "";

    if (history.length === 0) {
      this.hsbList.innerHTML = '<p class="hsb-empty">Aucune conversation pour l\'instant.</p>';
      return;
    }

    const indexedHistory = history
      .map((entry, originalIdx) => ({ ...entry, originalIdx }))
      .reverse();

    const groups = new Map();
    for (const entry of indexedHistory) {
      const label = new Date(entry.date).toLocaleDateString("fr-FR", {
        weekday: "long", day: "numeric", month: "long"
      });
      if (!groups.has(label)) groups.set(label, []);
      groups.get(label).push(entry);
    }

    for (const [day, entries] of groups) {
      const dayLabel = document.createElement("p");
      dayLabel.className = "hsb-day-label";
      dayLabel.textContent = day;
      this.hsbList.appendChild(dayLabel);

      for (const entry of entries) {
        const item = document.createElement("div");
        item.className = "hsb-item";
        const question = document.createElement("span");
        question.className = "hsb-question";
        question.textContent = entry.question;
        item.appendChild(question);
        item.addEventListener("click", () => this._loadHistoryToChat(entry.originalIdx));
        this.hsbList.appendChild(item);
      }
    }
  }

  _loadHistoryToChat(targetIdx) {
    if (!this._conversationMode) {
      this._conversationMode = true;
      this.screen.classList.add('has-conversation');
    }

    const history = JSON.parse(localStorage.getItem("odin_history") || "[]");
    this.chatMessages.innerHTML = "";

    history.forEach((entry, idx) => {
      const userBubble = document.createElement("div");
      userBubble.className = "bubble bubble-user";
      userBubble.textContent = entry.question;
      if (idx === targetIdx) userBubble.dataset.target = "true";

      const odinBubble = document.createElement("div");
      odinBubble.className = "bubble bubble-odin";
      odinBubble.textContent = entry.response;

      this.chatMessages.appendChild(userBubble);
      this.chatMessages.appendChild(odinBubble);
    });

    this._closeHistory();

    const target = this.chatMessages.querySelector("[data-target]");
    if (target) {
      target.scrollIntoView({ behavior: "smooth", block: "start" });
      target.classList.add("bubble-flash");
      setTimeout(() => target.classList.remove("bubble-flash"), 1200);
    }
  }

  _saveToHistory(question, response) {
    const history = JSON.parse(localStorage.getItem("odin_history") || "[]");
    history.push({ date: new Date().toISOString(), question, response });
    localStorage.setItem("odin_history", JSON.stringify(history));
  }

  _showToast(message) {
    this.toast.textContent = message;
    this.toast.classList.add("visible");
    clearTimeout(this._toastTimer);
    this._toastTimer = setTimeout(() => this.toast.classList.remove("visible"), 2800);
  }
}

document.addEventListener("DOMContentLoaded", () => new OdinApp());
