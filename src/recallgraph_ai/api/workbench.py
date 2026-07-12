from __future__ import annotations


DEFAULT_WORKBENCH_QUESTION = "Which recalled products show fire or burn risk, and what evidence supports that?"


def render_workbench_html() -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>RecallGraph AI Workbench</title>
  <style>
    :root {{
      color-scheme: light;
      --bg: #f5f7fa;
      --panel: #ffffff;
      --panel-soft: #f9fafc;
      --ink: #182033;
      --muted: #5f6b7c;
      --line: #d8dee8;
      --accent: #0f6b63;
      --accent-strong: #084c46;
      --danger: #9d3b2f;
      --warn: #925900;
      --ok: #176a42;
      --focus: #315fba;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      line-height: 1.45;
    }}
    header {{
      background: var(--panel);
      border-bottom: 1px solid var(--line);
    }}
    .shell {{
      width: min(1240px, calc(100vw - 32px));
      margin: 0 auto;
    }}
    .mast {{
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto;
      gap: 20px;
      align-items: center;
      padding: 18px 0;
    }}
    h1 {{
      margin: 0 0 4px;
      font-size: 28px;
      letter-spacing: 0;
    }}
    .subtitle {{
      margin: 0;
      color: var(--muted);
      max-width: 780px;
    }}
    .statusbar {{
      display: grid;
      grid-template-columns: repeat(3, 112px);
      gap: 8px;
    }}
    .metric, .panel, .source, .citation, .trace-step, .gate {{
      border: 1px solid var(--line);
      border-radius: 8px;
      background: var(--panel);
    }}
    .metric {{
      padding: 8px 10px;
      min-height: 64px;
    }}
    .metric span {{
      display: block;
      color: var(--muted);
      font-size: 12px;
    }}
    .metric strong {{
      display: block;
      font-size: 18px;
      margin-top: 4px;
    }}
    main {{
      display: grid;
      grid-template-columns: minmax(340px, 420px) minmax(0, 1fr);
      gap: 16px;
      padding: 16px 0 34px;
    }}
    .panel {{
      padding: 16px;
      min-width: 0;
    }}
    .panel + .panel {{ margin-top: 16px; }}
    h2 {{
      margin: 0 0 12px;
      font-size: 18px;
      letter-spacing: 0;
    }}
    label {{
      display: block;
      color: var(--muted);
      font-size: 13px;
      font-weight: 700;
      margin-bottom: 6px;
    }}
    textarea, input {{
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 10px 11px;
      font: inherit;
      color: var(--ink);
      background: #fff;
    }}
    textarea {{
      min-height: 132px;
      resize: vertical;
    }}
    .row {{
      display: grid;
      grid-template-columns: 110px 1fr;
      gap: 10px;
      align-items: end;
      margin-top: 12px;
    }}
    .sources {{
      display: grid;
      gap: 8px;
      margin-top: 12px;
    }}
    .source {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      padding: 10px;
      background: var(--panel-soft);
    }}
    .source label {{
      display: flex;
      gap: 8px;
      align-items: center;
      margin: 0;
      color: var(--ink);
      font-size: 14px;
      font-weight: 700;
    }}
    .source input {{ width: auto; }}
    .actions {{
      display: flex;
      gap: 10px;
      margin-top: 14px;
    }}
    button {{
      appearance: none;
      border: 1px solid var(--accent);
      border-radius: 8px;
      background: var(--accent);
      color: #fff;
      min-height: 40px;
      padding: 8px 13px;
      font: inherit;
      font-weight: 800;
      cursor: pointer;
    }}
    button.secondary {{
      background: #fff;
      color: var(--accent-strong);
    }}
    button:focus-visible, textarea:focus-visible, input:focus-visible {{
      outline: 3px solid rgba(49, 95, 186, 0.28);
      outline-offset: 2px;
    }}
    .tabs {{
      display: flex;
      gap: 6px;
      border-bottom: 1px solid var(--line);
      margin: -16px -16px 16px;
      padding: 8px 8px 0;
      overflow-x: auto;
    }}
    .tab {{
      border-color: transparent;
      background: transparent;
      color: var(--muted);
      border-radius: 8px 8px 0 0;
      min-height: 36px;
      white-space: nowrap;
    }}
    .tab[aria-selected="true"] {{
      background: #e9f5f3;
      color: var(--accent-strong);
      border-color: #c5ddda;
    }}
    .view {{ display: none; }}
    .view.active {{ display: block; }}
    .answer {{
      border-left: 4px solid var(--accent);
      background: #eef8f6;
      padding: 12px;
      border-radius: 8px;
      margin-bottom: 14px;
    }}
    .kpis {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 8px;
      margin-bottom: 14px;
    }}
    .citation, .trace-step, .gate {{
      padding: 12px;
      margin-top: 10px;
      background: var(--panel-soft);
    }}
    .citation h3, .trace-step h3, .gate h3 {{
      margin: 0 0 5px;
      font-size: 15px;
    }}
    .muted {{ color: var(--muted); }}
    .pill {{
      display: inline-flex;
      align-items: center;
      border-radius: 999px;
      padding: 2px 8px;
      font-size: 12px;
      font-weight: 800;
      background: #e9f5f3;
      color: var(--ok);
    }}
    .pill.warn {{ background: #fff4df; color: var(--warn); }}
    .pill.bad {{ background: #fae8e4; color: var(--danger); }}
    .empty {{
      padding: 28px;
      border: 1px dashed var(--line);
      border-radius: 8px;
      color: var(--muted);
      text-align: center;
      background: #fff;
    }}
    pre {{
      overflow: auto;
      max-height: 520px;
      border-radius: 8px;
      background: #101827;
      color: #e5edf7;
      padding: 12px;
    }}
    @media (max-width: 900px) {{
      .mast, main {{ display: block; }}
      .statusbar {{
        grid-template-columns: 1fr;
        margin-top: 14px;
      }}
      main {{ padding-top: 12px; }}
      .row {{ grid-template-columns: 1fr; }}
      .kpis {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
  <header>
    <div class="shell mast">
      <div>
        <h1>RecallGraph AI</h1>
        <p class="subtitle">Product-safety risk workbench with cited retrieval, agent traces, source readiness, and eval gates.</p>
      </div>
      <div class="statusbar" aria-label="System status">
        <div class="metric"><span>Liveness</span><strong id="live-status">loading</strong></div>
        <div class="metric"><span>Readiness</span><strong id="ready-status">loading</strong></div>
        <div class="metric"><span>Eval Gate</span><strong id="eval-status">loading</strong></div>
      </div>
    </div>
  </header>
  <main class="shell">
    <aside>
      <div class="panel">
        <h2>Query</h2>
        <label for="question">Question</label>
        <textarea id="question">{DEFAULT_WORKBENCH_QUESTION}</textarea>
        <div class="row">
          <div>
            <label for="top-k">Top K</label>
            <input id="top-k" type="number" min="1" max="20" value="5">
          </div>
          <div>
            <label>Source Filters</label>
            <div id="source-filters" class="sources"></div>
          </div>
        </div>
        <div class="actions">
          <button id="run-query" type="button">Run Query</button>
          <button id="refresh" class="secondary" type="button">Refresh</button>
        </div>
      </div>
      <div class="panel">
        <h2>Sources</h2>
        <div id="source-list" class="sources"></div>
      </div>
    </aside>
    <section class="panel">
      <div class="tabs" role="tablist">
        <button class="tab" type="button" role="tab" aria-selected="true" data-tab="brief">Risk Brief</button>
        <button class="tab" type="button" role="tab" aria-selected="false" data-tab="trace">Trace</button>
        <button class="tab" type="button" role="tab" aria-selected="false" data-tab="evals">Evals</button>
        <button class="tab" type="button" role="tab" aria-selected="false" data-tab="raw">Raw</button>
      </div>
      <div id="brief" class="view active"></div>
      <div id="trace" class="view"></div>
      <div id="evals" class="view"></div>
      <div id="raw" class="view"></div>
    </section>
  </main>
  <script>
    const state = {{
      health: null,
      sources: null,
      evals: null,
      brief: null,
      error: null
    }};

    const $ = (id) => document.getElementById(id);
    const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({{
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#039;"
    }}[char]));

    async function requestJson(path, options = {{}}) {{
      const response = await fetch(path, {{
        ...options,
        headers: {{
          "content-type": "application/json",
          "x-client-id": "workbench-local",
          ...(options.headers || {{}})
        }}
      }});
      const data = await response.json();
      if (!response.ok) {{
        const message = data.error?.message || `Request failed: ${{response.status}}`;
        throw new Error(message);
      }}
      return data;
    }}

    function pill(status) {{
      const value = String(status || "unknown");
      const css = value === "ready" || value === "ok" || value === "pass" ? "" : value === "stale" || value === "degraded" ? " warn" : " bad";
      return `<span class="pill${{css}}">${{esc(value)}}</span>`;
    }}

    function renderStatus() {{
      $("live-status").textContent = state.health?.status || "unknown";
      $("ready-status").textContent = state.health?.readiness || state.sources?.status || "unknown";
      $("eval-status").textContent = state.evals?.failed === 0 ? "pass" : state.evals ? "fail" : "unknown";
    }}

    function renderSources() {{
      const sources = state.sources?.sources || [];
      $("source-filters").innerHTML = sources.map((source) => `
        <div class="source">
          <label><input type="checkbox" value="${{esc(source.name)}}"> ${{esc(source.name)}}</label>
          ${{pill(source.status)}}
        </div>
      `).join("");
      $("source-list").innerHTML = sources.map((source) => `
        <div class="source">
          <div>
            <strong>${{esc(source.name)}}</strong>
            <div class="muted">${{esc(source.records_indexed)}} records · ${{esc(source.reason)}}</div>
          </div>
          ${{pill(source.status)}}
        </div>
      `).join("");
    }}

    function renderBrief() {{
      if (state.error) {{
        $("brief").innerHTML = `<div class="empty">${{esc(state.error)}}</div>`;
        return;
      }}
      if (!state.brief) {{
        $("brief").innerHTML = '<div class="empty">No brief loaded.</div>';
        return;
      }}
      const brief = state.brief;
      $("brief").innerHTML = `
        <div class="kpis">
          <div class="metric"><span>Severity</span><strong>${{esc(brief.severity)}}</strong></div>
          <div class="metric"><span>Confidence</span><strong>${{esc(brief.confidence)}}</strong></div>
          <div class="metric"><span>Citations</span><strong>${{esc(brief.citations?.length || 0)}}</strong></div>
        </div>
        <div class="answer">${{esc(brief.answer)}}</div>
        <h2>Citations</h2>
        ${{(brief.citations || []).map((citation) => `
          <article class="citation">
            <h3>${{esc(citation.title)}}</h3>
            <div class="muted">${{esc(citation.source)}} · ${{esc(citation.record_id)}}</div>
            <p>${{esc(citation.text)}}</p>
          </article>
        `).join("")}}
      `;
    }}

    function renderTrace() {{
      const trace = state.brief?.trace || [];
      $("trace").innerHTML = trace.length ? trace.map((step) => `
        <article class="trace-step">
          <h3>${{esc(step.agent)}}</h3>
          <div>${{esc(step.decision)}}</div>
          <div class="muted">${{esc(step.notes)}}</div>
        </article>
      `).join("") : '<div class="empty">No trace loaded.</div>';
    }}

    function renderEvals() {{
      const evals = state.evals;
      if (!evals) {{
        $("evals").innerHTML = '<div class="empty">No eval result loaded.</div>';
        return;
      }}
      $("evals").innerHTML = `
        <div class="kpis">
          <div class="metric"><span>Passed</span><strong>${{esc(evals.passed)}} / ${{esc(evals.case_count)}}</strong></div>
          <div class="metric"><span>Term Coverage</span><strong>${{esc(evals.mean_expected_term_coverage)}}</strong></div>
          <div class="metric"><span>Source Coverage</span><strong>${{esc(evals.mean_source_coverage)}}</strong></div>
        </div>
        ${{(evals.results || []).map((result) => `
          <article class="gate">
            <h3>${{esc(result.case_id)}} ${{pill(result.passed ? "pass" : "fail")}}</h3>
            <div class="muted">${{esc(result.notes)}}</div>
          </article>
        `).join("")}}
      `;
    }}

    function renderRaw() {{
      $("raw").innerHTML = `<pre><code>${{esc(JSON.stringify(state, null, 2))}}</code></pre>`;
    }}

    function selectTab(name) {{
      document.querySelectorAll(".tab").forEach((item) => {{
        item.setAttribute("aria-selected", item.dataset.tab === name ? "true" : "false");
      }});
      document.querySelectorAll(".view").forEach((view) => {{
        view.classList.toggle("active", view.id === name);
      }});
    }}

    function renderAll() {{
      renderStatus();
      renderSources();
      renderBrief();
      renderTrace();
      renderEvals();
      renderRaw();
    }}

    async function refresh() {{
      state.error = null;
      const [health, sources, evals] = await Promise.all([
        requestJson("/health"),
        requestJson("/sources"),
        requestJson("/evals/latest")
      ]);
      state.health = health;
      state.sources = sources;
      state.evals = evals;
      renderAll();
    }}

    async function runQuery() {{
      state.error = null;
      const filters = [...document.querySelectorAll('#source-filters input:checked')].map((input) => input.value);
      try {{
        state.brief = await requestJson("/query", {{
          method: "POST",
          body: JSON.stringify({{
            question: $("question").value,
            top_k: Number($("top-k").value),
            source_filters: filters
          }})
        }});
      }} catch (error) {{
        state.error = error.message;
      }}
      renderAll();
    }}

    document.querySelectorAll(".tab").forEach((tab) => {{
      tab.addEventListener("click", () => {{
        selectTab(tab.dataset.tab);
      }});
    }});

    $("run-query").addEventListener("click", runQuery);
    $("refresh").addEventListener("click", refresh);
    selectTab("brief");
    refresh().then(runQuery).catch((error) => {{
      state.error = error.message;
      renderAll();
    }});
  </script>
</body>
</html>
"""
