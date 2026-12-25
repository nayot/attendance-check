// Student page for live votes and short answers. Polls the server every 2 s.
// Each student answers once: a vote is chosen, then sent with Send; a short answer is sent once.
// Neither can be changed afterwards. A question may have a time limit, counted down here with
// the server's clock.
(() => {
  const root = document.getElementById("live");
  const join = root.dataset.join;
  const csrf = root.dataset.csrf;
  const { COLORS, INKS, shape, t } = window.LiveKit;
  const $ = (id) => document.getElementById(id);
  let current = null;   // activity shown
  let last = "";        // last poll payload without the server time, to skip re-rendering
  let busy = false;
  let timer = null;
  let skew = 0;         // server clock minus this phone's clock, in ms
  let pick = null;      // vote tile chosen but not sent yet
  let shownUp = false;  // the page already shows "Time's up" for the current question

  function show(view) {
    for (const v of ["v-wait", "v-ended", "v-question"]) $(v).hidden = v !== view;
  }

  function error(msg) {
    $("live-error").hidden = !msg;
    $("live-error").textContent = msg || "";
  }

  // Takes a server reply, notes the clock difference and renders it if anything but the time changed.
  function receive(text) {
    const data = JSON.parse(text);
    if (data.activity) {
      skew = data.activity.now * 1000 - Date.now();
      delete data.activity.now;
    }
    const key = JSON.stringify(data);
    if (key !== last) { last = key; render(data); }
  }

  async function poll() {
    try {
      const res = await fetch(`${join}/poll`, { headers: { Accept: "application/json" } });
      if (res.status === 401) { location.reload(); return; }
      if (!res.ok) return;
      receive(await res.text());
    } catch (e) { /* offline for a moment; try again next tick */ }
  }

  async function send(path, body) {
    if (busy) return false;
    busy = true;
    error("");
    try {
      const res = await fetch(`${join}/${path}`, {
        method: "POST",
        headers: { "X-CSRF-Token": csrf, Accept: "application/json" },
        body: new URLSearchParams(body),
      });
      if (!res.ok) { error(await res.text()); poll(); return false; }
      receive(await res.text());
      if (navigator.vibrate) navigator.vibrate(30);
      return true;
    } catch (e) {
      error(t("No connection. Try again."));
      return false;
    } finally {
      busy = false;
    }
  }

  const left = (a) => (a.ends_at ? a.ends_at * 1000 - (Date.now() + skew) : null);
  const timeUp = (a) => a.time_up || (a.open && a.ends_at !== null && left(a) <= 0);
  const closed = (a) => !a.open || timeUp(a);

  function render(data) {
    if (data.ended) { show("v-ended"); clearInterval(timer); return; }
    const a = data.activity;
    if (!a) { current = null; show("v-wait"); return; }
    const fresh = !current || current.id !== a.id;
    current = a;
    show("v-question");
    if (fresh) {
      error("");
      pick = null;
      $("q-input").value = "";
      $("v-question").classList.remove("pop");
      void $("v-question").offsetWidth;
      $("v-question").classList.add("pop");
    }
    $("q-kind").textContent = a.kind === "vote" ? t("Vote") : t("Short answer");
    $("q-text").textContent = a.question || t("Answer the question your teacher asks.");
    $("q-text").classList.toggle("muted", !a.question);
    draw(a);
    tick();
  }

  function draw(a) {
    shownUp = timeUp(a);
    a.kind === "vote" ? renderVote(a) : renderText(a);
  }

  function status(text, cls = "") {
    $("q-status").className = `live-status ${cls}`;
    $("q-status").textContent = text;
  }

  function closedText(a, fallback) {
    return timeUp(a) ? "⏱ " + t("Time's up") : fallback;
  }

  function renderVote(a) {
    $("q-form").hidden = true;
    $("q-mine").replaceChildren();
    const voted = a.mine !== null && a.mine !== undefined;
    const shut = closed(a);
    const sel = voted ? a.mine : pick;
    if (voted) status("✓ " + t("Vote sent. Thanks!"), "ok");
    else if (shut) status(closedText(a, t("Voting is closed.")), "closed");
    else if (pick !== null) status(t("Tap Send to confirm. You can't change it after."));
    else status(t("Tap your answer"));
    const box = $("q-options");
    box.classList.toggle("many", a.options.length > 4);
    box.replaceChildren(...a.options.map((label, i) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "vote-tile" + (sel === i ? " chosen" : "") + (sel !== null && sel !== i ? " faded" : "");
      b.style.setProperty("--tile", COLORS[i % COLORS.length]);
      b.style.setProperty("--ink", INKS[i % INKS.length]);
      b.disabled = voted || shut;
      b.innerHTML = `${shape(i)}<span></span>${voted && a.mine === i ? '<b class="tick">✓</b>' : ""}`;
      b.querySelector("span").textContent = label;
      b.onclick = () => { pick = i; renderVote(current); };
      return b;
    }));
    $("q-vote-send").hidden = voted || shut || pick === null;
  }

  function renderText(a) {
    $("q-options").replaceChildren();
    $("q-vote-send").hidden = true;
    const sent = a.mine !== null && a.mine !== undefined;
    const shut = closed(a);
    $("q-form").hidden = sent || shut;
    $("q-input").maxLength = a.max_len;
    $("q-left").textContent = t("One answer each. You can't change it after you send.");
    if (sent) status("✓ " + t("Answer sent. Thanks!"), "ok");
    else if (shut) status(closedText(a, t("Answers are closed.")), "closed");
    else status("");
    $("q-mine").replaceChildren(...(sent ? [a.mine] : []).map((text) => {
      const li = document.createElement("li");
      li.textContent = text;
      return li;
    }));
  }

  function clock(ms) {
    const s = Math.ceil(Math.max(0, ms) / 1000);
    return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
  }

  // Counts down and closes the question on this phone the moment the time runs out.
  function tick() {
    const a = current;
    const el = $("q-timer");
    if (!a || !a.ends_at || !a.open) { el.hidden = true; return; }
    const ms = left(a);
    el.hidden = false;
    el.textContent = "⏱ " + clock(ms);
    el.classList.toggle("soon", ms <= 5000);
    if (timeUp(a) !== shownUp) draw(a);
  }

  $("q-vote-send").onclick = () => {
    if (current && pick !== null) send("vote", { activity: current.id, option: pick });
  };

  $("q-form").onsubmit = async (e) => {
    e.preventDefault();
    const text = $("q-input").value.trim();
    if (!text || !current) return;
    if (await send("answer", { activity: current.id, text })) $("q-input").value = "";
  };

  if (root.dataset.ended === "1") { show("v-ended"); return; }
  show("v-wait");
  poll();
  timer = setInterval(poll, 2000);
  setInterval(tick, 250);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) poll(); });
})();
