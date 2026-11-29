/* Civic AI front end: conversations, rendering, theme, shortcuts. */
(() => {
  "use strict";

  // ---------------------------------------------------------------- config
  const TOPICS = {
    garbage:     { label: "Garbage & sanitation", short: "Garbage",     icon: "trash-2",       prompt: "Garbage hasn't been collected in my street for a week. Who do I report it to?" },
    water:       { label: "Water & drainage",     short: "Water",       icon: "droplets",      prompt: "There's a water pipe leaking in my street. How do I report it?" },
    electricity: { label: "Electricity",          short: "Electricity", icon: "zap",           prompt: "My electricity has been out since morning. What should I do?" },
    gas:         { label: "Gas supply",           short: "Gas",         icon: "flame",         prompt: "I can smell gas in my kitchen. What should I do right now?" },
    roads:       { label: "Roads & streetlights", short: "Roads",       icon: "construction",  prompt: "There's a big pothole and broken streetlights on our main road. Who is responsible?" },
    crime:       { label: "Crime & police",       short: "Crime",       icon: "shield-alert",  prompt: "My phone was snatched. How do I file an FIR?" },
    emergency:   { label: "Emergencies",          short: "Emergency",   icon: "siren",         prompt: "There's been a road accident near my house. What do I do?" },
    general:     { label: "General",              short: "General",     icon: "landmark",      prompt: "" },
  };
  const STARTERS = ["garbage", "water", "electricity", "gas", "crime", "emergency"];

  const FOLLOW_UPS = {
    garbage:     ["Write a complaint letter for this", "What if they don't respond?", "Is there a helpline in Karachi?"],
    water:       ["Draft a complaint to WASA", "How do I escalate this?", "What if the water is contaminated?"],
    electricity: ["Write a complaint to my DISCO", "How do I dispute an overbilled meter?", "How do I report a fallen wire?"],
    gas:         ["Write a low-pressure complaint", "How do I dispute my gas bill?", "Is my gas heater safe at night?"],
    roads:       ["Draft a complaint to the municipality", "How do I report an open manhole?", "What if nobody fixes it?"],
    crime:       ["Write an FIR application", "What if police refuse the FIR?", "How do I report cyber fraud?"],
    emergency:   ["Which numbers work in Karachi?", "What documents should I keep ready?", "How do I report a slow response?"],
    general:     ["What can you help me with?", "How does the Citizen Portal work?", "Write a complaint letter"],
  };

  const LETTER_FOLLOW_UPS = ["Translate this letter to Urdu", "Make it shorter and firmer", "Where do I submit this?"];

  const THINKING_STEPS = ["Understanding your question…", "Searching the civic knowledge base…", "Writing your answer…"];
  const STORE_KEY = "civic-chats-v2";
  const MAX_CHATS = 25;
  const HISTORY_SENT = 6;

  // ---------------------------------------------------------------- state
  let chats = load();
  let current = null;       // active chat object
  let busy = false;

  const $ = (s) => document.querySelector(s);
  const els = {
    app: $("#app"), thread: $("#thread"), messages: $("#messages"), welcome: $("#welcome"),
    input: $("#msg"), form: $("#composer"), send: $("#sendBtn"), title: $("#chatTitle"),
    recent: $("#recentList"), topics: $("#topicList"), starters: $("#starterGrid"),
    charCount: $("#charCount"), toasts: $("#toasts"), status: $("#statusPill"), statusText: $("#statusText"),
  };

  // ---------------------------------------------------------------- storage
  function load() {
    try { return JSON.parse(localStorage.getItem(STORE_KEY)) || []; } catch { return []; }
  }
  function save() {
    chats.sort((a, b) => b.updated - a.updated);
    chats = chats.slice(0, MAX_CHATS);
    try { localStorage.setItem(STORE_KEY, JSON.stringify(chats)); } catch { /* quota: ignore */ }
  }
  const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 7);

  // ---------------------------------------------------------------- helpers
  function icons() { if (window.lucide) lucide.createIcons(); }
  function el(tag, cls, html) {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (html != null) n.innerHTML = html;
    return n;
  }
  function esc(s) { const d = document.createElement("div"); d.textContent = s; return d.innerHTML; }
  function md(text) {
    if (window.marked && window.DOMPurify) {
      const html = DOMPurify.sanitize(marked.parse(text, { breaks: true, gfm: true }));
      return html.replace(/<a /g, '<a target="_blank" rel="noopener noreferrer" ');
    }
    return esc(text).replace(/\n/g, "<br>");
  }
  function topicVar(t) { return `var(--t-${TOPICS[t] ? t : "general"})`; }
  function toast(msg, icon = "check") {
    const t = el("div", "toast", `<i data-lucide="${icon}"></i>${esc(msg)}`);
    els.toasts.appendChild(t); icons();
    setTimeout(() => { t.classList.add("out"); setTimeout(() => t.remove(), 260); }, 2000);
  }
  function scrollDown() { els.thread.scrollTop = els.thread.scrollHeight; }
  function plain(text) { return text.replace(/\*\*(.*?)\*\*/g, "$1").replace(/^#+\s*/gm, ""); }
  async function copy(text) {
    try { await navigator.clipboard.writeText(plain(text)); toast("Copied to clipboard"); }
    catch { toast("Couldn't copy", "x"); }
  }
  function download(text, name) {
    const blob = new Blob([plain(text)], { type: "text/plain;charset=utf-8" });
    const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: name });
    a.click(); URL.revokeObjectURL(a.href);
    toast("Letter downloaded", "download");
  }

  // ---------------------------------------------------------------- sidebar
  function renderTopics() {
    els.topics.innerHTML = "";
    Object.entries(TOPICS).filter(([k]) => k !== "general").forEach(([key, t]) => {
      const li = el("li");
      const b = el("button", "", `<span class="topic-dot" style="--c:${topicVar(key)}"><i data-lucide="${t.icon}"></i></span>${t.label}`);
      b.onclick = () => { closeDrawer(); newChat(); ask(t.prompt); };
      li.appendChild(b); els.topics.appendChild(li);
    });
  }

  function renderRecents() {
    els.recent.innerHTML = "";
    const list = chats.filter((c) => c.messages.length);
    if (!list.length) { els.recent.appendChild(el("li", "recent-empty", "No conversations yet")); return; }
    list.forEach((c) => {
      const li = el("li");
      const row = el("div", "recent-item" + (current && c.id === current.id ? " active" : ""));
      row.tabIndex = 0; row.setAttribute("role", "button");
      row.innerHTML = `<i data-lucide="message-square"></i><span class="title">${esc(c.title)}</span>
        <button class="del" aria-label="Delete conversation"><i data-lucide="trash-2"></i></button>`;
      row.onclick = (e) => { if (!e.target.closest(".del")) { openChat(c.id); closeDrawer(); } };
      row.onkeydown = (e) => { if (e.key === "Enter") { openChat(c.id); closeDrawer(); } };
      row.querySelector(".del").onclick = () => deleteChat(c.id);
      li.appendChild(row); els.recent.appendChild(li);
    });
    icons();
  }

  function renderStarters() {
    els.starters.innerHTML = "";
    STARTERS.forEach((key, i) => {
      const t = TOPICS[key];
      const b = el("button", "starter",
        `<span class="topic-dot" style="--c:${topicVar(key)}"><i data-lucide="${t.icon}"></i></span>
         <strong>${t.label}</strong><span>${esc(t.prompt)}</span>`);
      b.style.setProperty("--c", topicVar(key));
      b.style.setProperty("--i", i);
      b.onclick = () => ask(t.prompt);
      els.starters.appendChild(b);
    });
  }

  // ---------------------------------------------------------------- chats
  function newChat() {
    if (busy) return;
    current = null;
    els.messages.innerHTML = "";
    els.welcome.hidden = false;
    els.title.textContent = "New conversation";
    renderRecents();
    els.input.focus();
  }

  function openChat(id) {
    if (busy) return;
    const c = chats.find((x) => x.id === id);
    if (!c) return;
    current = c;
    els.messages.innerHTML = "";
    els.welcome.hidden = true;
    els.title.textContent = c.title;
    c.messages.forEach((m, i) => {
      if (m.role === "user") renderUser(m.content);
      else renderBot(m, i === c.messages.length - 1);
    });
    renderRecents(); icons(); scrollDown();
  }

  function deleteChat(id) {
    chats = chats.filter((c) => c.id !== id);
    save();
    if (current && current.id === id) newChat(); else renderRecents();
    toast("Conversation deleted", "trash-2");
  }

  function ensureChat(firstMessage) {
    if (current) return current;
    const title = firstMessage.length > 48 ? firstMessage.slice(0, 46).trim() + "…" : firstMessage;
    current = { id: uid(), title, messages: [], updated: Date.now() };
    chats.unshift(current);
    els.title.textContent = title;
    return current;
  }

  // ---------------------------------------------------------------- rendering
  function renderUser(text) {
    els.welcome.hidden = true;
    const row = el("div", "msg-row user");
    const b = el("div", "bubble-user"); b.textContent = text;
    row.appendChild(b); els.messages.appendChild(row);
  }

  function botShell() {
    const row = el("div", "msg-row bot");
    row.appendChild(el("div", "avatar-ai", '<i data-lucide="landmark"></i>'));
    const body = el("div", "bot-body");
    row.appendChild(body);
    els.messages.appendChild(row);
    return { row, body };
  }

  function renderThinking() {
    const { row, body } = botShell();
    body.innerHTML = `<div class="thinking"><div class="thinking-dots"><i></i><i></i><i></i></div>
      <span class="thinking-text">${THINKING_STEPS[0]}</span></div>`;
    icons(); scrollDown();
    let step = 0;
    const label = body.querySelector(".thinking-text");
    const timer = setInterval(() => {
      step = Math.min(step + 1, THINKING_STEPS.length - 1);
      label.style.opacity = 0;
      setTimeout(() => { label.textContent = THINKING_STEPS[step]; label.style.opacity = 1; }, 180);
    }, 1100);
    return { remove() { clearInterval(timer); row.remove(); } };
  }

  function renderBot(m, isLast) {
    const { body } = botShell();
    const topic = TOPICS[m.intent] ? m.intent : "general";

    if (m.error) {
      const card = el("div", "answer-card error");
      card.innerHTML = `<div class="md">${md(m.content)}</div>`;
      const retry = el("button", "chip-btn", '<i data-lucide="rotate-ccw"></i>Try again');
      retry.style.marginTop = "12px";
      retry.onclick = () => retryLast();
      card.appendChild(retry);
      body.appendChild(card);
      icons(); return;
    }

    let card;
    if (m.is_action) {
      card = el("div", "answer-card letter-card");
      const head = el("div", "letter-head", `<i data-lucide="file-text"></i><span>Drafted complaint letter</span>`);
      const c = el("button", "chip-btn", '<i data-lucide="copy"></i>Copy'); c.onclick = () => copy(m.content);
      const d = el("button", "chip-btn", '<i data-lucide="download"></i>.txt'); d.onclick = () => download(m.content, "complaint-letter.txt");
      head.append(c, d);
      const lb = el("div", "letter-body", `<div class="md">${md(m.content)}</div>`);
      card.append(head, lb);
    } else {
      card = el("div", "answer-card", `<div class="md">${md(m.content)}</div>`);
    }
    body.appendChild(card);

    // meta row: topic, match, sources, actions
    const meta = el("div", "meta-row");
    if (topic !== "general") {
      meta.appendChild(el("span", "tag", `<i data-lucide="${TOPICS[topic].icon}"></i>${TOPICS[topic].short}`))
        .style.setProperty("--c", topicVar(topic));
    }
    if (typeof m.confidence === "number" && !m.is_action) {
      const mc = m.confidence >= 60 ? "var(--accent)" : m.confidence >= 35 ? "var(--gold)" : "var(--danger)";
      const match = el("span", "match", `<span class="match-bar"><i style="--mc:${mc}"></i></span>${m.confidence}% match`);
      match.title = "How closely the knowledge base matched your question";
      meta.appendChild(match);
      requestAnimationFrame(() => setTimeout(() => { match.querySelector("i").style.width = m.confidence + "%"; }, 30));
    }
    (m.sources || []).forEach((s) => meta.appendChild(el("span", "tag source", `<i data-lucide="book-open"></i>${esc(s)}`)));
    const actions = el("div", "meta-actions");
    const cp = el("button", "mini-btn", '<i data-lucide="copy"></i>'); cp.title = "Copy answer"; cp.setAttribute("aria-label", "Copy answer");
    cp.onclick = () => copy(m.content);
    actions.appendChild(cp);
    if (isLast) {
      const rg = el("button", "mini-btn", '<i data-lucide="rotate-ccw"></i>'); rg.title = "Regenerate"; rg.setAttribute("aria-label", "Regenerate answer");
      rg.onclick = () => retryLast();
      actions.appendChild(rg);
    }
    meta.appendChild(actions);
    body.appendChild(meta);

    if (isLast && m.intent !== undefined && m.confidence !== null) {
      const f = el("div", "followups");
      (m.is_action ? LETTER_FOLLOW_UPS : FOLLOW_UPS[topic] || FOLLOW_UPS.general).forEach((q, i) => {
        const chip = el("button", "chip-btn", `<i data-lucide="corner-down-right"></i>${esc(q)}`);
        chip.style.setProperty("--i", i);
        chip.onclick = () => ask(q);
        f.appendChild(chip);
      });
      body.appendChild(f);
    }
    icons();
  }

  function clearFollowups() {
    els.messages.querySelectorAll(".followups").forEach((n) => n.remove());
    els.messages.querySelectorAll('.mini-btn[aria-label="Regenerate answer"]').forEach((n) => n.remove());
  }

  // ---------------------------------------------------------------- talking to the API
  async function ask(text) {
    text = (text || "").trim();
    if (!text || busy) return;
    const chat = ensureChat(text);
    const history = chat.messages.filter((m) => !m.error).slice(-HISTORY_SENT)
      .map((m) => ({ role: m.role, content: m.content }));

    clearFollowups();
    chat.messages.push({ role: "user", content: text });
    chat.updated = Date.now(); save(); renderRecents();
    renderUser(text);
    els.input.value = ""; autosize(); updateComposer();
    await request(chat, text, history);
  }

  async function request(chat, text, history) {
    setBusy(true);
    const thinking = renderThinking();
    let msg;
    try {
      const res = await fetch("/get", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text, history }),
      });
      const data = await res.json().catch(() => ({}));
      if (res.ok) {
        msg = { role: "assistant", content: data.response, intent: data.intent, is_action: data.is_action,
                confidence: data.confidence, sources: data.sources || [] };
        setStatus(true);
      } else {
        const reason = data.error || data.response ||
          (res.status === 429 ? "You're sending messages too quickly. Please wait a moment." : "The server had a problem.");
        msg = { role: "assistant", content: reason, error: true };
        setStatus(res.status !== 503);
      }
    } catch {
      msg = { role: "assistant", content: "⚠️ Couldn't reach the server. Check your internet connection and try again.", error: true };
      setStatus(false);
    }
    thinking.remove();
    chat.messages.push(msg);
    chat.updated = Date.now(); save(); renderRecents();
    renderBot(msg, true);
    setBusy(false);
    scrollDown();
  }

  function retryLast() {
    if (busy || !current) return;
    const msgs = current.messages;
    if (msgs.length && msgs[msgs.length - 1].role === "assistant") msgs.pop();
    const last = msgs[msgs.length - 1];
    if (!last || last.role !== "user") return;
    const history = msgs.slice(0, -1).filter((m) => !m.error).slice(-HISTORY_SENT)
      .map((m) => ({ role: m.role, content: m.content }));
    const rows = els.messages.querySelectorAll(".msg-row");
    if (rows.length) rows[rows.length - 1].remove();
    request(current, last.content, history);
  }

  function setBusy(v) {
    busy = v;
    updateComposer();
    els.app.setAttribute("aria-busy", v ? "true" : "false");
  }
  function setStatus(online) {
    els.status.classList.toggle("off", !online);
    els.statusText.textContent = online ? "Online" : "Unavailable";
  }

  // ---------------------------------------------------------------- composer
  function autosize() {
    els.input.style.height = "auto";
    els.input.style.height = Math.min(els.input.scrollHeight, 180) + "px";
  }
  function updateComposer() {
    const n = els.input.value.trim().length;
    els.send.disabled = busy || n === 0;
    const len = els.input.value.length;
    els.charCount.textContent = len > 700 ? `${len} / 1000` : "";
    els.charCount.classList.toggle("warn", len > 900);
  }

  // ---------------------------------------------------------------- theme
  function applyTheme(pref) {
    localStorage.setItem("civic-theme", pref);
    const dark = pref === "dark" || (pref === "system" && matchMedia("(prefers-color-scheme: dark)").matches);
    document.documentElement.setAttribute("data-theme", dark ? "dark" : "light");
    document.documentElement.setAttribute("data-theme-pref", pref);
    document.querySelectorAll("[data-theme-opt]").forEach((b) =>
      b.setAttribute("aria-checked", String(b.dataset.themeOpt === pref)));
  }

  // ---------------------------------------------------------------- drawer
  function openDrawer() { els.app.classList.add("drawer-open"); }
  function closeDrawer() { els.app.classList.remove("drawer-open"); }

  // ---------------------------------------------------------------- greeting
  function greet() {
    const now = new Date(), h = now.getHours();
    const part = h < 5 ? "Good night" : h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : "Good evening";
    const date = now.toLocaleDateString(undefined, { weekday: "long", month: "short", day: "numeric" });
    $("#greeting span").textContent = `${part} · ${date}`;
  }

  // ---------------------------------------------------------------- init
  function init() {
    renderTopics(); renderStarters(); renderRecents(); greet();
    applyTheme(localStorage.getItem("civic-theme") || "system");
    matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => {
      if ((localStorage.getItem("civic-theme") || "system") === "system") applyTheme("system");
    });
    document.querySelectorAll("[data-theme-opt]").forEach((b) => (b.onclick = () => applyTheme(b.dataset.themeOpt)));

    els.form.addEventListener("submit", (e) => { e.preventDefault(); ask(els.input.value); });
    els.input.addEventListener("input", () => { autosize(); updateComposer(); });
    els.input.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); ask(els.input.value); }
    });

    $("#newChat").onclick = () => { closeDrawer(); newChat(); };
    $("#letterCta").onclick = () => {
      els.input.value = "Write a complaint letter about ";
      autosize(); updateComposer(); els.input.focus();
    };
    $("#openSidebar").onclick = openDrawer;
    $("#closeSidebar").onclick = closeDrawer;
    $("#scrim").onclick = closeDrawer;

    document.addEventListener("keydown", (e) => {
      const typing = /TEXTAREA|INPUT/.test(document.activeElement.tagName);
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") { e.preventDefault(); newChat(); }
      else if (e.key === "/" && !typing) { e.preventDefault(); els.input.focus(); }
      else if (e.key === "Escape") closeDrawer();
    });

    // deep link: /?q=...
    const q = new URLSearchParams(location.search).get("q");
    if (q) { history.replaceState(null, "", "/"); ask(q); }

    if (matchMedia("(max-width: 520px)").matches) els.input.placeholder = "Describe a civic issue…";
    icons(); updateComposer();
    if (!matchMedia("(max-width: 860px)").matches) els.input.focus();
  }

  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", init) : init();
})();
