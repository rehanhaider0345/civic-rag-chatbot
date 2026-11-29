let chatHistory = [];
let isLoading = false;
let stats = { total: 0, garbage: 0, emergency: 0, water: 0, electricity: 0, general: 0 };

const QUICK_ACTIONS = [
    { label: "🗑️ Report Garbage", message: "How do I report a garbage or waste issue in my area?" },
    { label: "🚨 Emergency Help", message: "What should I do in a civic emergency situation?" },
    { label: "💧 Water Issue", message: "How do I report a water supply or pipe leakage problem?" },
    { label: "⚡ Power Outage", message: "How do I report an electricity outage or load shedding issue?" },
];

const FOLLOW_UPS = {
    garbage: ["Write a complaint email for this", "What are the escalation steps?", "What are the health risks?"],
    emergency: ["Write an emergency complaint letter", "What documents do I need?", "Which hospital is nearest?"],
    water: ["Draft a water complaint application", "How do I escalate this?", "What if water is contaminated?"],
    electricity: ["Write an overbilling complaint", "How do I report a hazard?", "How to apply for new connection?"],
    general: ["Tell me more", "Who do I contact?", "Write a complaint letter for this"],
};

window.onload = function () {
    const container = document.getElementById("quickActions");
    if (container) {
        QUICK_ACTIONS.forEach(action => {
            const btn = document.createElement("button");
            btn.className = "quick-btn";
            btn.innerText = action.label;
            btn.onclick = () => {
                if (isLoading) return;
                document.getElementById("msg").value = action.message;
                send();
            };
            container.appendChild(btn);
        });
    }

    document.getElementById("msg").addEventListener("keypress", function (e) {
        if (e.key === "Enter") send();
    });

    updateStats();
};

function setLoading(state) {
    isLoading = state;
    const sendBtn = document.querySelector(".input-bar button");
    const input = document.getElementById("msg");
    
    
    if (sendBtn) {
        sendBtn.disabled = state;
        sendBtn.style.opacity = state ? "0.4" : "1";
        sendBtn.style.cursor = "pointer"; // always pointer, never not-allowed
    }

    
    if (input) input.disabled = state;
    document.querySelectorAll(".quick-btn").forEach(btn => {
        btn.disabled = state;
        btn.style.opacity = state ? "0.45" : "1";
        btn.style.cursor = "pointer"; // always pointer
    });
}

function send(overrideMessage) {
    if (isLoading) return;
    const input = document.getElementById("msg");
    const val = overrideMessage || input.value.trim();
    if (!val) return;

    addMessage(val, "user");
    input.value = "";
    chatHistory.push({ role: "user", content: val });

    setLoading(true);
    const typingEl = showTyping();

    fetch("/get", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: val, history: chatHistory })
    })
    .then(res => res.json())
    .then(data => {
        typingEl.remove();
        setLoading(false);

        const answer = data.response || "No response received.";
        const sources = data.sources || [];
        const intent = data.intent || "general";
        const isAction = data.is_action || false;
        const confidence = data.confidence ?? 0;

        addBotMessage(answer, sources, intent, isAction, confidence);
        chatHistory.push({ role: "assistant", content: answer });

        if (chatHistory.length > 20) chatHistory = chatHistory.slice(-20);

        // Update stats
        stats.total++;
        if (stats[intent] !== undefined) stats[intent]++;
        else stats.general++;
        updateStats();
    })
    .catch(() => {
        typingEl.remove();
        setLoading(false);
        addMessage("⚠️ Connection error. Please try again.", "bot");
    });
}

function addMessage(text, type) {
    document.getElementById("empty")?.remove();
    const chat = document.getElementById("chat");
    const wrap = document.createElement("div");
    wrap.className = "wrap " + (type === "user" ? "user-wrap" : "");

    const avatar = document.createElement("div");
    avatar.className = "avatar";
    avatar.innerText = type === "user" ? "U" : "AI";
    avatar.style.background = type === "user" ? "#16a34a" : "#0ea5e9";

    const msg = document.createElement("div");
    msg.className = "msg " + type;
    msg.innerText = text;

    if (type === "user") {
        wrap.appendChild(msg);
        wrap.appendChild(avatar);
    } else {
        wrap.appendChild(avatar);
        wrap.appendChild(msg);
    }

    chat.appendChild(wrap);
    chat.scrollTop = chat.scrollHeight;
}

function addBotMessage(text, sources, intent, isAction, confidence = 0) {
    document.getElementById("empty")?.remove();
    const chat = document.getElementById("chat");
    const wrap = document.createElement("div");
    wrap.className = "wrap";

    const avatar = document.createElement("div");
    avatar.className = "avatar";
    avatar.innerText = "AI";
    avatar.style.background = "#0ea5e9";

    const msgWrap = document.createElement("div");
    msgWrap.style.display = "flex";
    msgWrap.style.flexDirection = "column";
    msgWrap.style.maxWidth = "70%";

    const msg = document.createElement("div");
    msg.className = "msg bot";

    // If it's a drafted letter, show in a special styled box
    if (isAction) {
        msg.style.fontFamily = "monospace";
        msg.style.fontSize = "13px";
        msg.style.background = "rgba(14, 165, 233, 0.08)";
        msg.style.border = "1px solid rgba(14, 165, 233, 0.3)";
        msg.style.whiteSpace = "pre-wrap";

        const label = document.createElement("div");
        label.style.cssText = "font-size:11px;color:#38bdf8;margin-bottom:6px;font-weight:700;letter-spacing:0.05em;";
        label.innerText = "📝 DRAFTED APPLICATION";
        msg.appendChild(label);
    }

    const textNode = document.createElement("div");
    textNode.className = "md";
    if (window.marked && window.DOMPurify) {
        textNode.innerHTML = DOMPurify.sanitize(marked.parse(text, { breaks: true }));
        if (isAction) msg.style.whiteSpace = "normal";
    } else {
        textNode.innerText = text;
    }
    msg.appendChild(textNode);

    // Source tag
    if (sources.length > 0) {
        const src = document.createElement("span");
        src.className = "source-tag";
        src.innerText = "📄 Source: " + sources.join(", ");
        msg.appendChild(src);
    }

    // Intent badge
    if (intent && intent !== "general") {
        const badge = document.createElement("span");
        badge.className = "intent-badge";
        badge.innerText = "🏷️ " + capitalize(intent);
        msg.appendChild(badge);
    }

    // Confidence bar
    const confWrap = document.createElement("div");
    confWrap.className = "conf-wrap";

    const confLabel = document.createElement("span");
    confLabel.className = "conf-label";
    const confColor = confidence >= 70 ? "#22c55e" : confidence >= 40 ? "#f59e0b" : "#ef4444";
    confLabel.innerText = `⚡ Confidence: ${confidence}%`;
    confLabel.style.color = confColor;

    const confBarOuter = document.createElement("div");
    confBarOuter.className = "conf-bar-outer";

    const confBarInner = document.createElement("div");
    confBarInner.className = "conf-bar-inner";
    confBarInner.style.width = "0%";
    confBarInner.style.background = confColor;

    confBarOuter.appendChild(confBarInner);
    confWrap.appendChild(confLabel);
    confWrap.appendChild(confBarOuter);
    msg.appendChild(confWrap);

    // Animate bar after render
    setTimeout(() => {
        confBarInner.style.width = confidence + "%";
    }, 50);


    // Copy button
    const copyBtn = document.createElement("button");
    copyBtn.className = "copy-btn";
    copyBtn.innerText = "📋 Copy";
    copyBtn.onclick = () => {
        navigator.clipboard.writeText(text).then(() => {
            copyBtn.innerText = "✅ Copied!";
            setTimeout(() => copyBtn.innerText = "📋 Copy", 2000);
        });
    };
    msg.appendChild(copyBtn);

    msgWrap.appendChild(msg);

    // Follow-up suggestions
    const suggestions = FOLLOW_UPS[intent] || FOLLOW_UPS.general;
    const suggestRow = document.createElement("div");
    suggestRow.className = "suggest-row";
    suggestions.forEach(s => {
        const chip = document.createElement("button");
        chip.className = "suggest-chip";
        chip.innerText = s;
        chip.onclick = () => {
            if (isLoading) return;
            document.getElementById("msg").value = s;
            send();
        };
        suggestRow.appendChild(chip);
    });
    msgWrap.appendChild(suggestRow);

    wrap.appendChild(avatar);
    wrap.appendChild(msgWrap);
    chat.appendChild(wrap);
    chat.scrollTop = chat.scrollHeight;
}

function showTyping() {
    const chat = document.getElementById("chat");
    const wrap = document.createElement("div");
    wrap.className = "typing-wrap";

    const avatar = document.createElement("div");
    avatar.className = "typing-avatar";
    avatar.innerText = "AI";

    const box = document.createElement("div");
    box.className = "typing-box";
    box.innerHTML = `<div class="dot"></div><div class="dot"></div><div class="dot"></div>`;

    wrap.appendChild(avatar);
    wrap.appendChild(box);
    chat.appendChild(wrap);
    chat.scrollTop = chat.scrollHeight;
    return wrap;
}

function updateStats() {
    const el = document.getElementById("statsBox");
    if (!el) return;
    el.innerHTML = `
        <div class="stat-row">🔢 Queries: <strong>${stats.total}</strong></div>
        <div class="stat-row">🗑️ Garbage: <strong>${stats.garbage}</strong></div>
        <div class="stat-row">🚨 Emergency: <strong>${stats.emergency}</strong></div>
        <div class="stat-row">💧 Water: <strong>${stats.water}</strong></div>
        <div class="stat-row">⚡ Electricity: <strong>${stats.electricity}</strong></div>
    `;
}

function capitalize(str) {
    return str.charAt(0).toUpperCase() + str.slice(1);
}