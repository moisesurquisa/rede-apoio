const statusElement = document.getElementById("status");
const messagesElement = document.getElementById("messages");
const inputElement = document.getElementById("message-input");
const sendButton = document.getElementById("send-button");
const feedbackElement = document.getElementById("feedback");
const formElement = document.getElementById("message-form");
let lastMessageId = 0;
let connected = false;
let stopped = false;

function showFeedback(message, isError = false) {
    feedbackElement.textContent = message;
    feedbackElement.className = isError ? "feedback error" : "feedback";
}

function addMessage(message) {
    const item = document.createElement("div");
    const mine = message.sender_id === window.myAnonymousId;
    item.className = mine ? "message mine" : "message theirs";
    const text = document.createElement("p");
    text.textContent = message.content;
    item.appendChild(text);
    messagesElement.appendChild(item);
    messagesElement.scrollTop = messagesElement.scrollHeight;
}

async function startConversation() {
    try {
        const response = await fetch("/api/start", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({role: ROLE})
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Não foi possível iniciar.");
        if (data.status === "matched") {
            setConnected();
        } else {
            statusElement.textContent = ROLE === "estudante"
                ? "Aguardando um ouvinte disponível..."
                : "Você está disponível. Aguardando alguém que queira conversar...";
            pollStatus();
        }
    } catch (error) {
        statusElement.textContent = error.message;
    }
}

function setConnected() {
    connected = true;
    statusElement.textContent = "● Conversa conectada. Você já pode enviar mensagens.";
    inputElement.disabled = false;
    sendButton.disabled = false;
    inputElement.focus();
    pollMessages();
}

async function pollStatus() {
    if (stopped || connected) return;
    try {
        if (ROLE === "ouvinte") {
            const seek = await fetch("/api/seek");
            const seekData = await seek.json();
            if (seekData.status === "matched") {
                setConnected();
                return;
            }
        } else {
            const response = await fetch("/api/status");
            const data = await response.json();
            if (data.status === "active") {
                setConnected();
                return;
            }
            if (data.status === "closed") {
                statusElement.textContent = "Esta conversa foi encerrada.";
                stopped = true;
                return;
            }
        }
    } catch (error) {
        showFeedback("Problema de conexão. Tentando novamente...", true);
    }
    setTimeout(pollStatus, 2000);
}

async function pollMessages() {
    if (stopped || !connected) return;
    try {
        const response = await fetch(`/api/messages?after=${lastMessageId}`);
        const data = await response.json();
        if (data.status !== "active") {
            statusElement.textContent = "A conversa foi encerrada.";
            stopChat();
            return;
        }
        data.messages.forEach(message => {
            addMessage(message);
            lastMessageId = Math.max(lastMessageId, message.id);
        });
    } catch (error) {
        showFeedback("Não foi possível atualizar as mensagens.", true);
    }
    setTimeout(pollMessages, 1200);
}

formElement.addEventListener("submit", async event => {
    event.preventDefault();
    const message = inputElement.value.trim();
    if (!message) return;

    sendButton.disabled = true;
    try {
        const response = await fetch("/api/messages", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({message})
        });
        const data = await response.json();

        if (data.risk) {
            showFeedback(data.message, true);
        } else if (!response.ok) {
            showFeedback(data.message || data.error || "Mensagem não enviada.", true);
        } else {
            inputElement.value = "";
            showFeedback("Mensagem enviada.");
            await loadNewMessages();
        }
    } catch (error) {
        showFeedback("Erro ao enviar. Verifique sua conexão.", true);
    }
    sendButton.disabled = false;
    inputElement.focus();
});

async function loadNewMessages() {
    const response = await fetch(`/api/messages?after=${lastMessageId}`);
    const data = await response.json();
    data.messages.forEach(message => {
        addMessage(message);
        lastMessageId = Math.max(lastMessageId, message.id);
    });
}

function stopChat() {
    stopped = true;
    connected = false;
    inputElement.disabled = true;
    sendButton.disabled = true;
}

document.getElementById("end-button").addEventListener("click", async () => {
    if (!confirm("Deseja encerrar a conversa e apagar o histórico?")) return;
    await fetch("/api/end", {method: "POST"});
    stopChat();
    statusElement.textContent = "Conversa encerrada. O histórico foi apagado.";
    messagesElement.innerHTML = '<div class="system-message">Obrigado por participar. Cuide-se!</div>';
    showFeedback("");
    setTimeout(() => window.location.href = "/", 1800);
});

fetch("/api/me")
    .then(response => response.json())
    .then(data => { window.myAnonymousId = data.anonymous_id; })
    .catch(() => { window.myAnonymousId = ""; });

startConversation();
