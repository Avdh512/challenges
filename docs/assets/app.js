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
    if (a.state === "pending") return '<span class="tag amber">submitted · settling</span>';
    if (a.state === "retired") return '<span class="tag">retired anchor</span>';
    if (a.official) return '<span class="tag amber">target</span>';
    return '<span class="tag lime">our code</span>';
  }

  function renderCharts(D) {
    const runs = (D.next && D.next.runs) || [];
    renderScatter(runs);
    renderBars(runs);
    const sub = (D.submissions || []).find(s => s.id === "testrun_1");
    if (sub) renderLine(sub, (D.target || {}).score);
  }

  function renderScatter(runs) {
    const el = $("#strat-scatter");
    if (!el) return;
    const W = 560, H = 360, m = { l: 54, r: 18, t: 26, b: 44 };
    const xmin = 0.5, xmax = 0.8, ymin = 0.35, ymax = 0.6;
    const X = v => m.l + (v - xmin) / (xmax - xmin) * (W - m.l - m.r);
    const Y = v => H - m.b - (v - ymin) / (ymax - ymin) * (H - m.t - m.b);
    let s = `<svg class="chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="Variant comparison">`;
    for (let v = 0.5; v <= 0.8001; v += 0.05) {
      s += `<line class="grid" x1="${X(v)}" y1="${m.t}" x2="${X(v)}" y2="${H - m.b}"/>`;
      s += `<text x="${X(v)}" y="${H - m.b + 14}" text-anchor="middle">${v.toFixed(2)}</text>`;
    }
    for (let v = 0.35; v <= 0.6001; v += 0.05) {
      s += `<line class="grid" x1="${m.l}" y1="${Y(v)}" x2="${W - m.r}" y2="${Y(v)}"/>`;
      s += `<text x="${m.l - 8}" y="${Y(v) + 3}" text-anchor="end">${v.toFixed(2)}</text>`;
    }
    s += `<line class="axis" x1="${m.l}" y1="${H - m.b}" x2="${W - m.r}" y2="${H - m.b}"/>`;
    s += `<line class="axis" x1="${m.l}" y1="${m.t}" x2="${m.l}" y2="${H - m.b}"/>`;
    s += `<text x="${(m.l + W - m.r) / 2}" y="${H - 8}" text-anchor="middle">vs v4 →</text>`;
    s += `<text x="14" y="${(m.t + H - m.b) / 2}" text-anchor="middle" transform="rotate(-90 14 ${(m.t + H - m.b) / 2})">vs official →</text>`;
    s += `<text x="${X(0.72)}" y="${Y(0.585)}" class="lbl" opacity=".55">beats mirror</text>`;
    s += `<text x="${X(0.72)}" y="${Y(0.365)}" class="lbl" opacity=".55">beats v4</text>`;
    for (const r of runs) {
      const meta = r.meta_delta || 0;
      const rad = 7 + Math.min(10, Math.abs(meta) * 200);
      const col = meta >= 0 ? "#1e4b73" : "#c8371c";
      const cx = X(r.vs_v4), cy = Y(r.vs_official);
      s += `<circle class="pt" cx="${cx}" cy="${cy}" r="${rad}" fill="${col}" opacity=".85"/>`;
      const short = r.name.split("_2026")[0].replace("testrun_", "t");
      s += `<text x="${cx + rad + 4}" y="${cy + 3}" class="lbl">${esc(short)}</text>`;
    }
    s += `</svg>`;
    el.innerHTML = s;
  }

  function renderBars(runs) {
    const el = $("#strat-bars");
    if (!el) return;
    const W = 420, H = 300, m = { l: 78, r: 18, t: 10, b: 26 };
    const max = Math.max(0.06, ...runs.map(r => Math.abs(r.meta_delta || 0)));
    const mid = m.l + (W - m.l - m.r) / 2;
    const scale = (W - m.l - m.r) / 2 / max;
    const rowH = (H - m.t - m.b) / Math.max(1, runs.length);
    let s = `<svg class="chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="Meta delta by variant">`;
    runs.forEach((r, i) => {
      const y = m.t + i * rowH + rowH / 2;
      const meta = r.meta_delta || 0;
      const w = Math.abs(meta) * scale;
      const x = meta >= 0 ? mid : mid - w;
      s += `<text x="${m.l - 6}" y="${y + 3}" text-anchor="end" class="lbl">${esc(r.name.split("_2026")[0])}</text>`;
      s += `<rect x="${x}" y="${y - rowH * 0.25}" width="${Math.max(1, w)}" height="${rowH * 0.5}" fill="${meta >= 0 ? "#1e4b73" : "#c8371c"}"/>`;
      const lx = meta >= 0 ? mid - 4 : mid + 4;
      s += `<text x="${lx}" y="${y + 3}" text-anchor="${meta >= 0 ? "end" : "start"}" class="lbl">${meta >= 0 ? "+" : ""}${meta.toFixed(3)}</text>`;
    });
    s += `<line class="axis" x1="${mid}" y1="${m.t}" x2="${mid}" y2="${H - m.b}"/>`;
    s += `</svg>`;
    el.innerHTML = s;
  }

  function renderLine(sub, target) {
    const el = $("#strat-line");
    if (!el) return;
    const h = (sub.history || []).slice(-12);
    if (!h.length) return;
    const W = 420, H = 260, m = { l: 46, r: 18, t: 18, b: 30 };
    const min = Math.min(...h, 450), max = Math.max(...h, 600);
    const span = Math.max(1, max - min);
    const X = i => m.l + (h.length <= 1 ? 0.5 : i / (h.length - 1)) * (W - m.l - m.r);
    const Y = v => H - m.b - (v - min) / span * (H - m.t - m.b);
    let s = `<svg class="chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="testrun_1 ladder history">`;
    for (let k = 0; k < 4; k++) {
      const v = min + span * k / 3;
      s += `<line class="grid" x1="${m.l}" y1="${Y(v)}" x2="${W - m.r}" y2="${Y(v)}"/>`;
      s += `<text x="${m.l - 6}" y="${Y(v) + 3}" text-anchor="end">${Math.round(v)}</text>`;
    }
    const pts = h.map((v, i) => `${X(i)},${Y(v)}`).join(" ");
    s += `<polyline points="${pts}" fill="none" stroke="#c8371c" stroke-width="2"/>`;
    h.forEach((v, i) => { s += `<circle cx="${X(i)}" cy="${Y(v)}" r="3" fill="#c8371c"/>`; });
    if (target) {
      s += `<line x1="${m.l}" y1="${Y(target)}" x2="${W - m.r}" y2="${Y(target)}" stroke="#1e4b73" stroke-width="1" stroke-dasharray="4 3"/>`;
      s += `<text x="${W - m.r}" y="${Y(target) - 4}" text-anchor="end" class="lbl">target ${target.toFixed(1)}</text>`;
    }
    s += `<text x="${X(0)}" y="${H - 8}" text-anchor="middle">seed</text>`;
    s += `<text x="${X(h.length - 1)}" y="${H - 8}" text-anchor="middle">now</text>`;
    s += `</svg>`;
    el.innerHTML = s;
  }

  function render(D) {
    // live board (exclude retired)
    const live = D.submissions
      .filter(a => a.state !== "retired")
      .sort((a, b) => (Number(b.score) || 0) - (Number(a.score) || 0));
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

    renderCharts(D);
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
  refresh();

  // near-live: the GitHub Action refreshes data/status.json; the page re-reads it.
  async function refresh() {
    try {
      const res = await fetch("data/status.json", { cache: "no-store" });
      if (!res.ok) return;
      const next = await res.json();
      if (next && JSON.stringify(next) !== JSON.stringify(current)) {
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
