(() => {
  const base = window.GGA_DATA;
  if (!base) return;

  let current = base;
  const $ = (s, r = document) => r.querySelector(s);
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const has = v => v !== null && v !== undefined && v !== "" && !Number.isNaN(Number(v));
  const fmt = v => (has(v) ? Number(v).toFixed(3) : "—");
  const int = v => (has(v) ? Number(v).toLocaleString("en-US") : "—");

  function spark(a) {
    const h = (a.history || []).map(Number).filter(v => !Number.isNaN(v));
    if (h.length < 2) {
      return '<div class="spark-empty">awaiting score</div>';
    }
    const w = 100, ht = 46, pad = 3;
    const min = Math.min(...h), max = Math.max(...h);
    const span = Math.max(1e-6, max - min);
    const pts = h.map((v, i) => [
      pad + i * (w - 2 * pad) / Math.max(1, h.length - 1),
      ht - pad - (v - min) / span * (ht - 2 * pad)
    ]);
    const d = pts.map((p, i) => (i ? "L" : "M") + p[0].toFixed(2) + "," + p[1].toFixed(2)).join(" ");
    const fill = d + ` L ${w - pad},${ht} L ${pad},${ht} Z`;
    const id = "sg-" + a.id;
    return `<svg class="spark" viewBox="0 0 ${w} ${ht}" preserveAspectRatio="none" aria-hidden="true">
      <defs><linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="rgba(200,55,28,.22)"/><stop offset="1" stop-color="rgba(200,55,28,0)"/>
      </linearGradient></defs>
      <path class="fill" d="${fill}" fill="url(#${id})"/>
      <path class="line" d="${d}"/>
    </svg>`;
  }

  function statePill(a) {
    if (a.state === "scored") return '<span class="tag lime">scored</span>';
    if (a.state === "pending") return '<span class="tag amber">queued</span>';
    if (a.state === "queued") return '<span class="tag cyan">slot queue</span>';
    if (a.state === "error") return '<span class="tag" style="background:var(--red);color:#fff;border-color:var(--ink)">error</span>';
    if (a.state === "held") return '<span class="tag">held</span>';
    return '<span class="tag">' + esc(a.state || "unknown") + "</span>";
  }

  function scoreLabel(a) {
    if (a.state === "scored") return "public score";
    if (a.state === "pending") return "awaiting rerun";
    if (a.state === "queued") return "waiting for a slot";
    if (a.state === "held") return "not submitted";
    return "no score";
  }

  function subCard(a) {
    const ours = a.official ? "official sample · floor" : "our code";
    const tag = a.state === "held" ? "" : `· ref ${esc(a.ref || "")}`;
    const score = fmt(a.score);
    return `<article class="card agent-card reveal">
      <div class="agent-head">
        <div>
          <h3 class="agent-name">${esc(a.name)}</h3>
          <div class="agent-sub">${ours} ${tag}</div>
        </div>
        <div>
          <div class="score-big${a.state === "held" ? " seed" : ""}" data-count="${esc(score)}">${score}</div>
          <div class="score-label">${scoreLabel(a)}</div>
        </div>
      </div>
      ${spark(a)}
      <p style="margin:0;color:var(--muted);font-size:13px">${esc(a.policy || "")}${a.note ? " — " + esc(a.note) : ""}</p>
      <div class="agent-meta">
        ${statePill(a)}
        <span class="agent-links">
          ${a.code ? `<a class="mini-link" href="${a.code}" target="_blank" rel="noopener">Code ↗</a>` : ""}
          ${a.kaggle ? `<a class="mini-link" href="${a.kaggle}" target="_blank" rel="noopener">Kaggle ↗</a>` : ""}
        </span>
      </div>
    </article>`;
  }

  function render(D) {
    const all = [
      ...(D.submissions || []),
      ...(D.queued || []).map(h => ({ ...h, state: "queued", score: null, history: [], official: false })),
      ...(D.held || []).map(h => ({ ...h, state: "held", score: null, history: [], official: false }))
    ].sort((a, b) => {
      const rank = s => s === "scored" ? 0 : s === "pending" ? 1 : s === "queued" ? 2 : 3;
      const sa = has(a.score) ? Number(a.score) : -1;
      const sb = has(b.score) ? Number(b.score) : -1;
      if (sa !== sb) return sb - sa;
      return rank(a.state) - rank(b.state);
    });
    const live = $("#live-grid");
    if (live) live.innerHTML = all.map(subCard).join("");

    const games = $("#games-grid");
    if (games) {
      const gameCards = (D.games || []).map(g => `
        <div class="card">
          <div class="top"><span class="tag ${esc(g.tag || "")}">${esc(g.genre)}</span><span class="tag">ref ${int(g.reference)}</span></div>
          <h3>${esc(g.name)}</h3>
          <p>${esc(g.note || "")}</p>
        </div>`).join("");
      const infoCards = (D.info || []).map(c => `
        <div class="card">
          <div class="top"><span class="tag">${esc(c.tag)}</span><span class="tag">${esc(c.value)}</span></div>
          <h3>${esc(c.title)}</h3>
          <p>${c.text || ""}</p>
        </div>`).join("");
      games.innerHTML = gameCards + infoCards;
    }

    const phases = $("#phases");
    if (phases) {
      phases.innerHTML = (D.phases || []).map(p => `
        <div class="phase ${esc(p.state)}">
          <div class="n">${esc(p.n)} / ${p.state === "done" ? "done" : p.state === "now" ? "in progress" : "next"}</div>
          <h4>${esc(p.title)}</h4>
          <p>${esc(p.text)}</p>
        </div>`).join("");
    }

    const timeline = $("#timeline");
    if (timeline) {
      timeline.innerHTML = (D.days || []).map(d => `
        <div class="day reveal">
          <span class="dot"></span>
          <div class="date">${esc(d.date)}</div>
          <h4>${esc(d.title)}</h4>
          <ul>${(d.points || []).map(p => `<li>${p}</li>`).join("")}</ul>
          <div class="tags">${(d.tags || []).map(t => `<span class="tag">${esc(t)}</span>`).join("")}</div>
        </div>`).join("");
    }

    const setText = (sel, v) => { const el = $(sel); if (el) el.textContent = v; };
    setText("#stat-best", has(D.best) ? fmt(D.best) : "pending");
    setText("#stat-rank", D.rank != null ? `${D.rank} / ${int(D.teams)}` : `— / ${int(D.teams)}`);
    setText("#stat-teams", int(D.teams));
    setText("#stat-top", has(D.topPublic) ? fmt(D.topPublic) : "—");
    setText("#stat-slots", `${D.slotsUsed ?? "—"} / ${D.slotsTotal ?? "—"}`);
    setText("#updated", D.updated || "—");

    activate();
  }

  function activate() {
    const io = new IntersectionObserver(entries => {
      for (const e of entries) if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
    }, { threshold: 0.12 });
    document.querySelectorAll(".reveal").forEach(el => io.observe(el));
    setTimeout(() => {
      document.querySelectorAll(".reveal:not(.in)").forEach(el => el.classList.add("in"));
    }, 1400);
  }

  render(current);

  // near-live: the GitHub Action refreshes data/gga.json; the page re-reads it.
  async function refresh() {
    try {
      const res = await fetch("data/gga.json", { cache: "no-store" });
      if (!res.ok) return;
      const next = await res.json();
      if (next && JSON.stringify(next) !== JSON.stringify(current)) {
        current = next;
        render(current);
      }
    } catch (e) { /* file:// or offline: keep the embedded snapshot */ }
  }
  setInterval(refresh, 60000);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) refresh(); });

  // smooth anchor links
  document.querySelectorAll('a[href^="#"]').forEach(a => {
    a.addEventListener("click", ev => {
      const target = document.querySelector(a.getAttribute("href"));
      if (target) { ev.preventDefault(); target.scrollIntoView({ behavior: "smooth", block: "start" }); }
    });
  });
})();
