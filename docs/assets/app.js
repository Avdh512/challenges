(() => {
  const base = window.PTCG_DATA;
  if (!base) return;

  let current = base;
  const $ = (s, r = document) => r.querySelector(s);
  const fmt = n => Number(n).toFixed(1);
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  function spark(a) {
    const h = a.history && a.history.length ? a.history : [a.score];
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
    if (a.state === "seed") return '<span class="tag amber">seed · no rated games</span>';
    if (a.state === "retired") return '<span class="tag">retired anchor</span>';
    if (a.official) return '<span class="tag amber">target</span>';
    return '<span class="tag lime">our code</span>';
  }

  function render(D) {
    // live board (exclude retired)
    const live = D.submissions.filter(a => a.state !== "retired");
    $("#live-grid").innerHTML = live.map(a => `
      <article class="card agent-card reveal">
        <div class="agent-head">
          <div>
            <h3 class="agent-name">${esc(a.name)}</h3>
            <div class="agent-sub">${a.official ? "official sample · target" : "our code · chasing"} · ref ${a.ref}</div>
          </div>
          <div>
            <div class="score-big ${a.state === "seed" ? "seed" : ""}" data-count="${a.score}">${fmt(a.score)}</div>
            <div class="score-label">${a.state === "seed" ? "seed rating" : a.official ? "target rating" : "our rating"}</div>
          </div>
        </div>
        ${spark(a)}
        <div class="agent-meta">
          ${statePill(a)}
          <a class="mini-link" href="${a.kaggle}" target="_blank" rel="noopener">Kaggle ↗</a>
        </div>
      </article>`).join("");

    // agents grid
    const rowById = { dp: "Dragapult", iono: "Iono", luc: "Lucario (official)", abo: "Abomasnow" };
    const metaRows = [["Crustle", 0], ["Abomasnow", 1], ["Ogerpon", 2], ["Alakazam", 3], ["Lucario", 4], ["vs v4", 5]];
    $("#agents-grid").innerHTML = D.submissions.map(a => {
      const row = D.matrix.rows.find(r => r.agent === rowById[a.id]);
      const bars = row ? `<div class="bars">${metaRows.map(([lab, i]) => `
        <div class="bar-row"><span class="lab">${lab}</span>
        <span class="bar-track"><span class="bar-fill" style="width:${(row.vals[i] * 100).toFixed(0)}%"></span></span>
        <span class="val">${row.vals[i].toFixed(2)}</span></div>`).join("")}</div>` : "";
      return `<article class="card agent-card reveal">
        <div class="agent-head">
          <div>
            <h3 class="agent-name">${esc(a.name)}</h3>
            <div class="agent-sub">${a.official ? "official sample · target" : "our code · chasing"}</div>
          </div>
          ${statePill(a)}
        </div>
        <p style="margin:0;color:var(--muted);font-size:13px">${esc(a.note)}</p>
        ${bars}
        <div class="agent-meta">
          <span>${a.composite ? "composite " + a.composite.toFixed(3) : "baseline anchor"}</span>
          <span class="agent-links">
            <a class="mini-link" href="${a.code}" target="_blank" rel="noopener">Code ↗</a>
            <a class="mini-link" href="${a.kaggle}" target="_blank" rel="noopener">Kaggle ↗</a>
          </span>
        </div>
      </article>`;
    }).join("");

    // validation matrix
    const head = `<thead><tr><th>Agent</th>${D.matrix.cols.map(c => `<th>${c}</th>`).join("")}<th>Composite</th></tr></thead>`;
    const body = D.matrix.rows.map(r => `<tr><td>${esc(r.agent)}</td>${r.vals.map(v => {
      const cls = v >= 0.8 ? "good" : v >= 0.65 ? "mid" : "low";
      return `<td class="${cls}">${v.toFixed(2)}</td>`;
    }).join("")}<td class="good">${r.composite.toFixed(3)}</td></tr>`).join("");
    $("#matrix").innerHTML = `<table class="matrix">${head}<tbody>${body}</tbody></table>`;

    // composite bars
    const maxC = Math.max(...D.matrix.rows.map(r => r.composite));
    $("#composite").innerHTML = D.matrix.rows.map(r => `
      <div class="bar-row" style="grid-template-columns:150px 1fr 52px">
        <span class="lab" style="font-size:12px;color:var(--ink)">${esc(r.agent)}</span>
        <span class="bar-track"><span class="bar-fill" style="width:${(r.composite / maxC * 100).toFixed(0)}%;transform:scaleX(1)"></span></span>
        <span class="val">${r.composite.toFixed(3)}</span>
      </div>`).join("");

    // phases
    $("#phases").innerHTML = D.phases.map(p => `
      <div class="phase ${p.state}">
        <div class="n">${p.n} / ${p.state === "done" ? "done" : p.state === "now" ? "in progress" : "next"}</div>
        <h4>${esc(p.title)}</h4>
        <p>${esc(p.text)}</p>
      </div>`).join("");

    // day-wise timeline
    $("#timeline").innerHTML = D.days.map(d => `
      <div class="day reveal">
        <span class="dot"></span>
        <div class="date">${d.date}</div>
        <h4>${esc(d.title)}</h4>
        <ul>${d.points.map(p => `<li>${p}</li>`).join("")}</ul>
        <div class="tags">${d.tags.map(t => `<span class="tag">${esc(t)}</span>`).join("")}</div>
      </div>`).join("");

    // hero stats
    const setText = (sel, v) => { const el = $(sel); if (el) el.textContent = v; };
    setText("#stat-target", D.target ? fmt(D.target.score) : fmt(D.best));
    setText("#stat-ourbest", fmt(D.ourBest || 0));
    setText("#stat-gap", fmt(D.gap || 0));
    setText("#stat-rank", D.leaderboard ? `${D.leaderboard.rank} / ${D.leaderboard.teams}` : "—");
    setText("#updated", D.updated);

    const n = D.next;
    if (n) {
      const p = n.projection || {};
      setText("#next-score", `${p.score_low ?? "?"}–${p.score_high ?? "?"}`);
      setText("#next-rank", `${p.rank_low ?? "?"}–${p.rank_high ?? "?"}`);
      setText("#next-current", fmt(n.current ?? 0));
      setText("#next-target", fmt(n.target ?? 0));
      setText("#next-rec", n.recommendation || "");
      setText("#next-tune", n.tuning_note || "");
      setText("#next-count", `${(n.runs || []).length} runs`);
      const fill = $("#next-range-fill");
      if (fill && p.score_high != null && p.score_low != null) {
        const span = Math.max(1, p.score_high - p.score_low);
        const pct = Math.max(4, Math.min(100, ((n.current ?? p.score_low) - p.score_low) / span * 100));
        fill.style.width = pct.toFixed(1) + "%";
      }
      const tbody = $("#next-runs");
      if (tbody) tbody.innerHTML = (n.runs || []).map(r => {
        const st = r.status === "done" ? '<span class="tag lime">done</span>'
          : r.status === "queued" ? '<span class="tag">queued</span>'
          : '<span class="tag amber">validating</span>';
        const vs = r.vs_official == null ? "—" : r.vs_official.toFixed(3);
        const v4 = r.vs_v4 == null ? "—" : r.vs_v4.toFixed(3);
        const md = r.meta_delta == null ? "—" : (r.meta_delta >= 0 ? "+" : "") + r.meta_delta.toFixed(3);
        return `<tr><td><a href="${r.kaggle}" target="_blank" rel="noopener">${esc(r.name.split("_2026")[0])}</a><div class="run-when">${esc(r.name.split("_2026")[1] || "")}</div></td><td>${esc(r.profile)}</td><td>${st}</td><td class="num">${vs}</td><td class="num">${v4}</td><td class="num">${md}</td></tr>`;
      }).join("");
    }
  }

  function activate() {
    const io = new IntersectionObserver(entries => {
      for (const e of entries) if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
    }, { threshold: 0.12 });
    document.querySelectorAll(".reveal").forEach(el => io.observe(el));

    setTimeout(() => {
      document.querySelectorAll(".reveal:not(.in)").forEach(el => el.classList.add("in"));
    }, 1400);

    const cio = new IntersectionObserver(entries => {
      for (const e of entries) {
        if (!e.isIntersecting) continue;
        const el = e.target;
        const target = parseFloat(el.dataset.count);
        const start = performance.now();
        const dur = 900;
        const tick = now => {
          const t = Math.min(1, (now - start) / dur);
          const eased = 1 - Math.pow(1 - t, 3);
          el.textContent = (target * eased).toFixed(1);
          if (t < 1) requestAnimationFrame(tick);
          else el.textContent = target.toFixed(1);
        };
        requestAnimationFrame(tick);
        cio.unobserve(el);
      }
    }, { threshold: 0.4 });
    document.querySelectorAll("[data-count]").forEach(el => cio.observe(el));
  }

  render(current);
  activate();

  // near-live: the GitHub Action refreshes data/status.json; the page re-reads it.
  async function refresh() {
    try {
      const res = await fetch("data/status.json", { cache: "no-store" });
      if (!res.ok) return;
      const next = await res.json();
      if (next && next.updated !== current.updated) {
        current = next;
        render(current);
        activate();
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
