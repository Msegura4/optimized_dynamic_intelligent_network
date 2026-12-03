"use strict";

const FRAME_HEIGHT = 680;
const ORB_SIZE = 360;
const ORB_CENTER = ORB_SIZE / 2;
const ORB_BASE_RADIUS = 90;
const PARTICLE_COUNT = 700;
const RING_COUNT = 9;
const RING_STEPS = 90;
const SPARK_COUNT = 30;
const MIN_RECORDING_MS = 500;
const PROCESSING_TIMEOUT_MS = 90000;
const LEVEL_GAIN = 5;

const COLOR_TOP = [120, 165, 232];
const COLOR_MIDDLE = [160, 135, 232];
const COLOR_BOTTOM = [240, 165, 155];
const COLOR_ACCENT = [185, 166, 240];
const COLOR_RING = [150, 128, 225];

const STATES = {
    IDLE: "idle",
    LISTENING: "listening",
    PROCESSING: "processing",
    RESPONSE: "response",
};

const STATUS_LABELS = {
    [STATES.IDLE]: "Touche l'orbe pour parler",
    [STATES.LISTENING]: "Je t'écoute…",
    [STATES.PROCESSING]: "Je réfléchis…",
    [STATES.RESPONSE]: "ODIN parle…",
};

const SPIN_SPEEDS = {
    [STATES.IDLE]: 0.12,
    [STATES.LISTENING]: 0.35,
    [STATES.PROCESSING]: 1.1,
    [STATES.RESPONSE]: 0.3,
};

const StreamlitBridge = {
    send(type, data) {
        window.parent.postMessage({ isStreamlitMessage: true, type, ...data }, "*");
    },
    setComponentReady() {
        this.send("streamlit:componentReady", { apiVersion: 1 });
    },
    setFrameHeight(height) {
        this.send("streamlit:setFrameHeight", { height });
    },
    setComponentValue(value) {
        this.send("streamlit:setComponentValue", { value, dataType: "json" });
    },
};

function mixColors(firstColor, secondColor, ratio) {
    return firstColor.map(
        (channel, index) => channel + (secondColor[index] - channel) * ratio
    );
}

function toRgba(color, alpha) {
    const [red, green, blue] = color.map(Math.round);
    return `rgba(${red},${green},${blue},${alpha.toFixed(2)})`;
}

function blobToBase64(blob) {
    return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result.split(",")[1]);
        reader.onerror = () => reject(reader.error);
        reader.readAsDataURL(blob);
    });
}

function base64ToArrayBuffer(base64Text) {
    const binary = atob(base64Text);
    const bytes = new Uint8Array(binary.length);
    for (let index = 0; index < binary.length; index++) {
        bytes[index] = binary.charCodeAt(index);
    }
    return bytes.buffer;
}

class AudioLevelMeter {
    constructor(analyser) {
        this.analyser = analyser;
        this.samples = new Uint8Array(analyser.fftSize);
    }

    read() {
        this.analyser.getByteTimeDomainData(this.samples);
        let sumOfSquares = 0;
        for (const sample of this.samples) {
            const centeredSample = (sample - 128) / 128;
            sumOfSquares += centeredSample * centeredSample;
        }
        const rootMeanSquare = Math.sqrt(sumOfSquares / this.samples.length);
        return Math.min(1, rootMeanSquare * LEVEL_GAIN);
    }
}

class VoiceRecorder {
    constructor(audioContext) {
        this.audioContext = audioContext;
        this.chunks = [];
        this.startedAt = 0;
    }

    async start() {
        this.stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        this.mediaRecorder = new MediaRecorder(this.stream);
        this.mediaRecorder.addEventListener("dataavailable", (event) => {
            if (event.data.size > 0) {
                this.chunks.push(event.data);
            }
        });

        const analyser = this.audioContext.createAnalyser();
        this.audioContext.createMediaStreamSource(this.stream).connect(analyser);
        this.levelMeter = new AudioLevelMeter(analyser);

        this.startedAt = performance.now();
        this.mediaRecorder.start();
    }

    getDurationMs() {
        return performance.now() - this.startedAt;
    }

    readLevel() {
        return this.levelMeter.read();
    }

    stop() {
        return new Promise((resolve) => {
            this.mediaRecorder.addEventListener(
                "stop",
                () => {
                    this.stream.getTracks().forEach((track) => track.stop());
                    resolve(
                        new Blob(this.chunks, { type: this.mediaRecorder.mimeType })
                    );
                },
                { once: true }
            );
            this.mediaRecorder.stop();
        });
    }
}

class ResponsePlayer {
    constructor(audioContext) {
        this.audioContext = audioContext;
        this.source = null;
        this.levelMeter = null;
    }

    async play(audioBase64, onEnded) {
        const audioBuffer = await this.audioContext.decodeAudioData(
            base64ToArrayBuffer(audioBase64)
        );
        const analyser = this.audioContext.createAnalyser();
        this.levelMeter = new AudioLevelMeter(analyser);

        this.source = this.audioContext.createBufferSource();
        this.source.buffer = audioBuffer;
        this.source.connect(analyser);
        analyser.connect(this.audioContext.destination);
        this.source.addEventListener("ended", onEnded, { once: true });
        this.source.start();
    }

    readLevel() {
        return this.levelMeter ? this.levelMeter.read() : 0;
    }

    stop() {
        if (this.source) {
            this.source.stop();
        }
    }
}

class OrbRenderer {
    constructor(canvas) {
        this.context = canvas.getContext("2d");
        this.mode = STATES.IDLE;
        this.level = 0.1;
        this.rotation = 0;
        this.readMeasuredLevel = () => 0;
        this.particles = this.buildParticles();
        this.lastFrameTime = performance.now();

        const pixelRatio = window.devicePixelRatio || 1;
        canvas.style.width = `${ORB_SIZE}px`;
        canvas.style.height = `${ORB_SIZE}px`;
        canvas.width = ORB_SIZE * pixelRatio;
        canvas.height = ORB_SIZE * pixelRatio;
        this.context.scale(pixelRatio, pixelRatio);

        requestAnimationFrame((frameTime) => this.drawFrame(frameTime));
    }

    buildParticles() {
        const goldenAngle = Math.PI * (3 - Math.sqrt(5));
        const particles = [];
        for (let index = 0; index < PARTICLE_COUNT; index++) {
            const height = 1 - ((index + 0.5) * 2) / PARTICLE_COUNT;
            const ringRadius = Math.sqrt(1 - height * height);
            const angle = goldenAngle * index;
            const heightRatio = (height + 1) / 2;
            const baseColor =
                heightRatio < 0.5
                    ? mixColors(COLOR_BOTTOM, COLOR_MIDDLE, heightRatio * 2)
                    : mixColors(COLOR_MIDDLE, COLOR_TOP, (heightRatio - 0.5) * 2);

            particles.push({
                x: Math.cos(angle) * ringRadius,
                y: height,
                z: Math.sin(angle) * ringRadius,
                seed: ((index * 7919) % 97) / 97,
                color: baseColor,
            });
        }
        return particles;
    }

    computeTargetLevel(timeSeconds) {
        if (this.mode === STATES.LISTENING) {
            return Math.max(0.15, this.readMeasuredLevel());
        }
        if (this.mode === STATES.RESPONSE) {
            return Math.max(0.2, this.readMeasuredLevel());
        }
        if (this.mode === STATES.PROCESSING) {
            return 0.22 + 0.08 * Math.sin(timeSeconds * 2);
        }
        return 0.1 + 0.04 * Math.sin(timeSeconds * 1.2);
    }

    drawFrame(frameTime) {
        const deltaSeconds = Math.min(0.05, (frameTime - this.lastFrameTime) / 1000);
        const timeSeconds = frameTime / 1000;
        this.lastFrameTime = frameTime;

        const targetLevel = this.computeTargetLevel(timeSeconds);
        this.level += (targetLevel - this.level) * Math.min(1, deltaSeconds * 10);
        this.rotation += SPIN_SPEEDS[this.mode] * deltaSeconds;

        const radius = ORB_BASE_RADIUS * (1 + this.level * 0.12);
        this.context.clearRect(0, 0, ORB_SIZE, ORB_SIZE);
        this.drawGlow(radius);
        this.drawRings(radius, timeSeconds);
        this.drawParticles(radius, timeSeconds);
        this.drawSparks(radius, timeSeconds);

        requestAnimationFrame((nextFrameTime) => this.drawFrame(nextFrameTime));
    }

    drawGlow(radius) {
        const glow = this.context.createRadialGradient(
            ORB_CENTER, ORB_CENTER, 0, ORB_CENTER, ORB_CENTER, radius * 1.7
        );
        glow.addColorStop(0, "rgba(255,255,255,0.55)");
        glow.addColorStop(0.35, toRgba(COLOR_ACCENT, 0.35));
        glow.addColorStop(1, toRgba(COLOR_ACCENT, 0));
        this.context.fillStyle = glow;
        this.context.beginPath();
        this.context.arc(ORB_CENTER, ORB_CENTER, radius * 1.7, 0, Math.PI * 2);
        this.context.fill();
    }

    drawRings(radius, timeSeconds) {
        const processingBoost = this.mode === STATES.PROCESSING ? 0.2 : 0;
        this.context.lineWidth = 1.2;
        this.context.strokeStyle = toRgba(
            COLOR_RING, 0.4 + 0.2 * this.level + processingBoost
        );

        for (let ringIndex = 0; ringIndex < RING_COUNT; ringIndex++) {
            const direction = ringIndex % 2 ? 1 : -1;
            this.context.beginPath();
            for (let step = 0; step <= RING_STEPS; step++) {
                const angle = (step / RING_STEPS) * Math.PI * 2;
                const wave =
                    1.14 +
                    0.05 * Math.sin(3 * angle + timeSeconds * 0.7 + ringIndex * 0.9) +
                    0.03 * Math.sin(7 * angle - timeSeconds * 1.3 + ringIndex) +
                    this.level * 0.14 *
                        Math.sin(5 * angle + timeSeconds * 4 + ringIndex * 1.7);
                const rotatedAngle = angle + this.rotation * 0.3 * direction;
                const pointX = ORB_CENTER + Math.cos(rotatedAngle) * radius * wave;
                const pointY =
                    ORB_CENTER +
                    Math.sin(rotatedAngle) * radius * wave *
                        (0.95 + 0.05 * Math.sin(ringIndex));
                if (step === 0) {
                    this.context.moveTo(pointX, pointY);
                } else {
                    this.context.lineTo(pointX, pointY);
                }
            }
            this.context.closePath();
            this.context.stroke();
        }
    }

    drawParticles(radius, timeSeconds) {
        const rotationCosine = Math.cos(this.rotation);
        const rotationSine = Math.sin(this.rotation);
        const tiltCosine = Math.cos(0.35);
        const tiltSine = Math.sin(0.35);

        for (const particle of this.particles) {
            const noise =
                Math.sin(3 * particle.x + timeSeconds * 1.1) *
                    Math.cos(2.5 * particle.y - timeSeconds * 0.9) +
                0.6 * Math.sin(4 * particle.z + 2 * particle.y + timeSeconds * 1.7);
            let distance = 1 + 0.07 * noise + this.level * 0.22 * noise;
            if (particle.seed > 0.86) {
                distance +=
                    this.level *
                    (0.25 + 0.5 * Math.abs(Math.sin(timeSeconds * 3 + particle.seed * 40)));
            }

            const spreadX = particle.x * distance;
            const spreadY = particle.y * distance;
            const spreadZ = particle.z * distance;
            const turnedX = spreadX * rotationCosine - spreadZ * rotationSine;
            const turnedZ = spreadX * rotationSine + spreadZ * rotationCosine;
            const tiltedY = spreadY * tiltCosine - turnedZ * tiltSine;
            const tiltedZ = spreadY * tiltSine + turnedZ * tiltCosine;

            const perspective = 3 / (3 - tiltedZ);
            const depth = Math.max(0, Math.min(1, (tiltedZ + 1.3) / 2.6));

            this.context.fillStyle = toRgba(particle.color, 0.35 + 0.65 * depth);
            this.context.beginPath();
            this.context.arc(
                ORB_CENTER + turnedX * radius * perspective,
                ORB_CENTER - tiltedY * radius * perspective,
                0.9 + 1.5 * depth,
                0,
                Math.PI * 2
            );
            this.context.fill();
        }
    }

    drawSparks(radius, timeSeconds) {
        for (let sparkIndex = 0; sparkIndex < SPARK_COUNT; sparkIndex++) {
            const angle = sparkIndex * 2.39996 + this.rotation * 0.3;
            const sparkRadius =
                radius * (1.12 + 0.06 * Math.sin(sparkIndex * 1.7 + timeSeconds));
            const alpha = 0.25 + 0.6 * Math.abs(Math.sin(timeSeconds * 2 + sparkIndex));

            this.context.fillStyle = toRgba(COLOR_RING, alpha);
            this.context.beginPath();
            this.context.arc(
                ORB_CENTER + Math.cos(angle) * sparkRadius,
                ORB_CENTER + Math.sin(angle) * sparkRadius,
                1.4,
                0,
                Math.PI * 2
            );
            this.context.fill();
        }
    }
}

class VoiceOrbApp {
    constructor() {
        this.orbButton = document.getElementById("orb-button");
        this.statusLabel = document.getElementById("status-label");
        this.responseCard = document.getElementById("response-card");
        this.responseText = document.getElementById("response-text");
        this.toggleTextButton = document.getElementById("toggle-text-button");
        this.attachButton = document.getElementById("attach-button");
        this.attachmentInput = document.getElementById("attachment-input");
        this.attachmentChip = document.getElementById("attachment-chip");
        this.attachmentPreview = document.getElementById("attachment-preview");
        this.attachmentRemoveButton = document.getElementById("attachment-remove-button");

        this.orb = new OrbRenderer(document.getElementById("orb-canvas"));
        this.state = STATES.IDLE;
        this.audioContext = null;
        this.recorder = null;
        this.player = null;
        this.pendingImageBase64 = null;
        this.lastResponseId = null;
        this.processingTimer = null;

        this.bindEvents();
        this.setState(STATES.IDLE);
    }

    bindEvents() {
        this.orbButton.addEventListener("click", () => this.handleOrbClick());
        this.toggleTextButton.addEventListener("click", () => this.toggleResponseText());
        this.attachButton.addEventListener("click", () => this.attachmentInput.click());
        this.attachmentInput.addEventListener("change", () => this.attachSelectedImage());
        this.attachmentRemoveButton.addEventListener("click", () => this.removeAttachment());
    }

    setState(state) {
        this.state = state;
        this.orb.mode = state;
        this.orb.readMeasuredLevel = () => 0;
        this.statusLabel.textContent = STATUS_LABELS[state];
    }

    async ensureAudioContext() {
        if (!this.audioContext) {
            this.audioContext = new AudioContext();
            this.player = new ResponsePlayer(this.audioContext);
        }
        await this.audioContext.resume();
    }

    handleOrbClick() {
        if (this.state === STATES.IDLE) {
            this.startListening();
        } else if (this.state === STATES.LISTENING) {
            this.stopListening();
        } else if (this.state === STATES.RESPONSE) {
            this.player.stop();
        }
    }

    async startListening() {
        try {
            await this.ensureAudioContext();
            this.recorder = new VoiceRecorder(this.audioContext);
            await this.recorder.start();
        } catch (error) {
            this.statusLabel.textContent = "Autorise le micro pour parler";
            return;
        }

        this.hideResponseText();
        this.setState(STATES.LISTENING);
        this.orb.readMeasuredLevel = () => this.recorder.readLevel();
    }

    async stopListening() {
        this.setState(STATES.PROCESSING);
        const durationMs = this.recorder.getDurationMs();
        const recordedAudio = await this.recorder.stop();

        if (durationMs < MIN_RECORDING_MS) {
            this.setState(STATES.IDLE);
            return;
        }

        const audioBase64 = await blobToBase64(recordedAudio);
        StreamlitBridge.setComponentValue({
            id: Date.now(),
            audio_base64: audioBase64,
            mime_type: recordedAudio.type,
            image_base64: this.pendingImageBase64,
        });
        this.removeAttachment();
        this.startProcessingTimer();
    }

    startProcessingTimer() {
        clearTimeout(this.processingTimer);
        this.processingTimer = setTimeout(() => {
            if (this.state === STATES.PROCESSING) {
                this.setState(STATES.IDLE);
            }
        }, PROCESSING_TIMEOUT_MS);
    }

    handleRender(args) {
        const responseId = args.response_id;
        if (responseId === null || responseId === this.lastResponseId) {
            return;
        }

        this.lastResponseId = responseId;
        clearTimeout(this.processingTimer);
        this.showResponseText(args.response_text);

        if (args.response_audio_base64) {
            this.playResponse(args.response_audio_base64);
        } else {
            this.setState(STATES.IDLE);
        }
    }

    async playResponse(audioBase64) {
        this.setState(STATES.RESPONSE);
        this.orb.readMeasuredLevel = () => this.player.readLevel();
        try {
            await this.player.play(audioBase64, () => this.setState(STATES.IDLE));
        } catch (error) {
            this.setState(STATES.IDLE);
        }
    }

    showResponseText(text) {
        this.responseText.textContent = text;
        this.responseCard.hidden = true;
        this.toggleTextButton.textContent = "Afficher le texte";
        this.toggleTextButton.hidden = false;
    }

    hideResponseText() {
        this.responseCard.hidden = true;
        this.toggleTextButton.hidden = true;
    }

    toggleResponseText() {
        this.responseCard.hidden = !this.responseCard.hidden;
        this.toggleTextButton.textContent = this.responseCard.hidden
            ? "Afficher le texte"
            : "Masquer le texte";
    }

    async attachSelectedImage() {
        const selectedImage = this.attachmentInput.files[0];
        this.attachmentInput.value = "";
        if (!selectedImage) {
            return;
        }

        this.pendingImageBase64 = await blobToBase64(selectedImage);
        this.attachmentPreview.src = URL.createObjectURL(selectedImage);
        this.attachmentChip.hidden = false;
    }

    removeAttachment() {
        this.pendingImageBase64 = null;
        this.attachmentChip.hidden = true;
        URL.revokeObjectURL(this.attachmentPreview.src);
        this.attachmentPreview.removeAttribute("src");
    }
}

const voiceOrbApp = new VoiceOrbApp();

window.addEventListener("message", (event) => {
    if (event.data.type === "streamlit:render") {
        voiceOrbApp.handleRender(event.data.args);
    }
});

StreamlitBridge.setComponentReady();
StreamlitBridge.setFrameHeight(FRAME_HEIGHT);
