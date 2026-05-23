'use strict';

const chatWindow = document.getElementById('chat-window');
const userInput  = document.getElementById('user-input');
const sendBtn    = document.getElementById('send-btn');
const voiceBtn   = document.getElementById('voice-btn');

// ─── Add message helper ────────────────────────────────────────────────────
function addMessage(content, sender, extras = {}) {
    const wrapper = document.createElement('div');
    wrapper.className = `message ${sender}-message`;

    const icon = document.createElement('div');
    icon.className = 'msg-icon';
    icon.textContent = sender === 'bot' ? '🌙' : '👤';

    const msgContent = document.createElement('div');
    msgContent.className = 'msg-content';

    if (typeof content === 'string') {
        // Convert line breaks to paragraphs
        content.split('\n').filter(l => l.trim()).forEach(line => {
            const p = document.createElement('p');
            p.textContent = line;
            msgContent.appendChild(p);
        });
    } else {
        msgContent.appendChild(content);
    }

    // Append evidence block
    if (extras.evidence && extras.evidence.length > 0) {
        const ev = document.createElement('div');
        ev.className = 'evidence-block';
        ev.innerHTML = `<strong>Evidence Excerpts</strong>`;
        extras.evidence.slice(0, 2).forEach(e => {
            const p = document.createElement('div');
            p.className = 'evidence-text';
            p.textContent = '"' + e + '"';
            ev.appendChild(p);
        });
        msgContent.appendChild(ev);
    }

    // Append source tags
    if (extras.sources && extras.sources.length > 0) {
        const src = document.createElement('div');
        src.className = 'sources-block';
        src.innerHTML = `<strong>Sources</strong>`;
        extras.sources.forEach(s => {
            const tag = document.createElement('span');
            tag.className = 'source-tag';
            tag.textContent = s.replace(/-/g, ' ').replace(/_/g, ' ');
            src.appendChild(tag);
        });
        msgContent.appendChild(src);
    }

    wrapper.appendChild(icon);
    wrapper.appendChild(msgContent);
    chatWindow.appendChild(wrapper);
    chatWindow.scrollTo({ top: chatWindow.scrollHeight, behavior: 'smooth' });
    return wrapper;
}

// ─── Loading indicator ────────────────────────────────────────────────────
function addLoading() {
    const wrapper = document.createElement('div');
    wrapper.className = 'message bot-message';

    const icon = document.createElement('div');
    icon.className = 'msg-icon';
    icon.textContent = '🌙';

    const loader = document.createElement('div');
    loader.className = 'loading-indicator';
    loader.innerHTML = `
        Searching authentic sources...
        <div class="loading-dots">
            <span></span><span></span><span></span>
        </div>`;

    wrapper.appendChild(icon);
    wrapper.appendChild(loader);
    chatWindow.appendChild(wrapper);
    chatWindow.scrollTo({ top: chatWindow.scrollHeight, behavior: 'smooth' });
    return wrapper;
}

// ─── Send message ─────────────────────────────────────────────────────────
async function handleSend() {
    const text = userInput.value.trim();
    if (!text) return;

    addMessage(text, 'user');
    userInput.value = '';
    userInput.disabled = true;
    sendBtn.disabled = true;

    const loadEl = addLoading();

    try {
        const resp = await fetch('/api/ask', {
            method:  'POST',
            headers: { 'Content-Type': 'application/json' },
            body:    JSON.stringify({ question: text })
        });

        if (!resp.ok) {
            const err = await resp.json().catch(() => ({}));
            throw new Error(err.detail || `Server error ${resp.status}`);
        }

        const data = await resp.json();
        loadEl.remove();

        addMessage(
            data.answer || 'The provided authentic sources do not contain a direct answer to this question. And Allah knows best.',
            'bot',
            { sources: data.sources, evidence: data.evidence }
        );

    } catch (err) {
        loadEl.remove();
        addMessage(
            `Error: ${err.message}\n\nPlease check that the server is running and your API key is set.`,
            'bot'
        );
    } finally {
        userInput.disabled = false;
        sendBtn.disabled   = false;
        userInput.focus();
    }
}

// ─── Voice input (Web Speech API) ────────────────────────────────────────
let recognition = null;
let isRecording = false;

function setupVoice() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
        voiceBtn.title = 'Voice not supported in this browser';
        voiceBtn.style.opacity = '0.4';
        return;
    }

    recognition = new SpeechRecognition();
    recognition.lang = 'en-US';
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    recognition.onresult = (e) => {
        const transcript = e.results[0][0].transcript;
        userInput.value = transcript;
        stopRecording();
        handleSend();
    };

    recognition.onerror = () => stopRecording();
    recognition.onend   = () => stopRecording();
}

function startRecording() {
    if (!recognition) return;
    isRecording = true;
    voiceBtn.classList.add('recording');
    recognition.start();
}

function stopRecording() {
    isRecording = false;
    voiceBtn.classList.remove('recording');
    try { recognition.stop(); } catch (_) {}
}

voiceBtn.addEventListener('click', () => {
    if (!recognition) { setupVoice(); }
    if (isRecording) { stopRecording(); } else { startRecording(); }
});

// ─── Event listeners ──────────────────────────────────────────────────────
sendBtn.addEventListener('click', handleSend);
userInput.addEventListener('keypress', e => { if (e.key === 'Enter') handleSend(); });

setupVoice();
