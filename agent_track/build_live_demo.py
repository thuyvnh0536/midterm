"""Build the self-contained root demo from a real Agent Track run."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACE_EVENTS = {
    "dispatch", "revision", "revision_request", "revision_started",
    "revision_completed", "recheck", "approval", "review", "human_review",
}
WRITE_KEYS = {"critic_checks", "critic_issues", "best_model", "backtests", "review"}
RESULT_FIELDS = {
    "dataset", "config", "model_sample", "best_model", "forecasts", "backtests",
    "dependence", "critic_checks", "critic_issues", "revision_history", "review",
}


def read_run(folder: Path) -> dict:
    results = json.loads((folder / "results.json").read_text(encoding="utf-8"))
    lines = (folder / "trace.jsonl").read_text(encoding="utf-8").splitlines()
    trace = [json.loads(line) for line in lines if line.strip()]
    if not isinstance(results, dict) or not trace:
        raise ValueError(f"Missing results or audit events in {folder}")
    evidence = [
        row for row in trace
        if row.get("event") in TRACE_EVENTS or row.get("key") in WRITE_KEYS
        or row.get("agent") in {"Human", "CriticAgent"} and row.get("event") != "tool_call"
    ]
    summary = {key: results[key] for key in sorted(RESULT_FIELDS & results.keys())}
    if "dependence" in summary:
        summary["dependence"] = {"regime_summary": summary["dependence"]["regime_summary"]}
    return {"results": summary, "audit": evidence, "trace_count": len(trace)}


def build(run: Path, baseline: Path | None, output: Path) -> None:
    data = {"run": read_run(run), "baseline": read_run(baseline) if baseline else None}
    encoded = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    encoded = encoded.replace("<", "\\u003c").replace("&", "\\u0026")
    output.write_text(PAGE.replace("__RUN_DATA__", encoded), encoding="utf-8")


PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<title>Live demo Agent Track · ATFB Group 10</title>
<style>
:root { --navy:#142638; --navy-dark:#122131; --teal:#127464; --teal-dark:#095c4e; --mist:#d1eee5; --paper:#f5f6f1; --white:#fff; --text:#203244; --muted:#4e6574; --line:#d6ded9; --gold:#f1da9c; --shadow:0 16px 55px #11233213; }
* { box-sizing:border-box }
body { margin:0; background:var(--paper); color:var(--text); font:16px/1.54 system-ui,-apple-system,"Segoe UI",sans-serif }
main { width:min(1170px,calc(100% - 56px)); margin:-27px auto 0; position:relative }
.hero { background:var(--navy-dark); color:var(--white); padding:29px 0 63px }
.hero-inner { max-width:1170px; width:calc(100% - 56px); margin:auto; display:flex; justify-content:space-between; gap:24px; align-items:end }
.kicker { color:#a6e4d3; font-size:.82rem; font-weight:700; letter-spacing:.1em; text-transform:uppercase; margin:0 0 8px }
h1,h2,h3,p { margin-top:0 }
h1 { margin-bottom:10px; font-size:clamp(2.1rem,5vw,3.8rem); line-height:1.07; letter-spacing:-.05em }
h2 { margin-bottom:10px; font-size:clamp(1.45rem,2.7vw,2.03rem); line-height:1.16; letter-spacing:-.035em }
h3 { margin-bottom:6px; font-size:1.05rem; letter-spacing:-.012em }
.hero p:last-child { color:#cfdfeb; margin-bottom:0; max-width:58ch; font-size:1.03rem }
.demo-badge { white-space:nowrap; color:#ffe8ad; border:1px solid #8a7952; border-radius:7px; padding:9px 12px; font-size:.87rem; font-weight:700 }
.layout { display:grid; grid-template-columns:minmax(0,1fr) 300px; gap:19px; align-items:start }
.panel,.side-section { background:var(--white); border:1px solid var(--line); border-radius:13px; box-shadow:var(--shadow) }
.panel { min-width:0 }
.steps { display:flex; flex-wrap:wrap; padding:12px; gap:7px; border-bottom:1px solid var(--line); background:#fafffc; border-radius:13px 13px 0 0 }
button,select { font:inherit }
button { color:var(--teal-dark); background:var(--white); border:1px solid #9ecdc2; border-radius:7px; padding:7px 12px; font-weight:650; cursor:pointer }
button:hover { background:#ebfaf5 }
button:focus-visible,select:focus-visible,a:focus-visible,summary:focus-visible { outline:3px solid #006c58; outline-offset:3px }
button[aria-current="step"] { color:var(--white); background:var(--teal-dark); border-color:var(--teal-dark) }
button:disabled { color:#8a9ba3; border-color:#dce3e1; cursor:default; background:white }
.stage { padding:25px 26px 23px; min-height:460px }
.stage .lead { color:var(--muted); font-size:1.035rem; max-width:66ch; margin-bottom:20px }
.step-name { font-weight:700; color:var(--teal-dark); font-size:.78rem; margin:0 0 8px; text-transform:uppercase; letter-spacing:.08em }
.stage p { max-width:75ch }
.stage p.note { font-size:.9rem; color:var(--muted) }
.paging { display:flex; justify-content:space-between; gap:10px; align-items:center; border-top:1px solid var(--line); padding:12px 24px }
.paging #next { color:white; background:var(--teal-dark); border-color:var(--teal-dark) }
.paging #next:hover { background:#063f36 }
.paging #next:disabled { color:#8a9ba3; background:white; border-color:var(--line) }
.progress { color:var(--muted); font-size:.9rem }
.metrics { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:9px; margin-bottom:20px }
.metric { border:1px solid #d7e6df; background:#f2faf6; border-radius:9px; padding:11px 13px; min-width:0 }
.metric strong { display:block; color:var(--teal-dark); font-size:clamp(1.25rem,2.6vw,2rem); line-height:1.16; letter-spacing:-.025em; overflow-wrap:anywhere }
.metric span { color:var(--muted); font-size:.88rem }
.pills { display:flex; flex-wrap:wrap; gap:7px; margin:0 0 20px; padding:0; list-style:none }
.pills li { background:#eef2f5; padding:5px 9px; color:#314b60; border-radius:5px; font-size:.86rem; font-weight:650 }
.side-section { padding:16px 17px; margin-bottom:13px }
.side-section p { margin-bottom:11px; color:var(--muted); font-size:.88rem }
#cue { color:var(--text); font-size:.95rem }
.time { margin:0 0 5px; color:var(--teal-dark); font-weight:700; font-size:.82rem }
.diagram { margin:18px 0 15px; padding:0; list-style:none; display:grid; gap:8px }
.diagram li { display:grid; grid-template-columns:135px 1fr; gap:8px; padding:8px 11px; background:#f0f5f4; border-radius:5px }
.diagram strong { color:#245348 }
.diagram span { color:var(--text) }
.code-box { font: .81rem/1.45 ui-monospace,Consolas,monospace; display:block; color:#edf8fc; background:#172b3c; padding:9px 10px; border-radius:6px; white-space:pre-wrap; overflow-wrap:anywhere }
.command { margin:10px 0 11px }
.command button { margin-top:7px; font-size:.79rem; padding:4px 9px }
.foot { color:var(--muted); padding:14px 0 19px; font-size:.86rem }
.foot a{ color:var(--teal-dark) }
.toolbar { display:flex; align-items:center; flex-wrap:wrap; gap:9px 15px; margin:9px 0 14px }
.toolbar label { font-size:.9rem; font-weight:650 }
select { color:var(--text); background:#fafffc; border:1px solid #9ecdc2; border-radius:5px; padding:5px }
.table-wrap { overflow:auto; margin:10px 0 14px; border:1px solid var(--line); border-radius:7px }
table { width:100%; border-collapse:collapse; font-size:.86rem; font-variant-numeric:tabular-nums }
caption { text-align:left; padding:7px 9px; font-size:.81rem; color:var(--muted) }
th,td { padding:6px 8px; text-align:right; white-space:nowrap; border-bottom:1px solid #e3ebe7 }
thead th { background:#e6f3ed; color:#154c42 }
td:first-child,th:first-child { text-align:left }
tbody tr:nth-child(even) { background:#f9fbfa }
tbody tr.chosen { background:#ddf4e9 }
tbody tr:last-child td { border-bottom:0 }
.callout { padding:12px 14px; margin:13px 0; border-radius:7px; background:#eaf7f1; border-left:4px solid #13816b }
.callout.warning { background:#fff5dd; border-left-color:#96711f }
.callout p { margin:0; font-size:.94rem }
.zone { display:inline-block; padding:2px 6px; border-radius:4px; background:#edf1f3; color:#425c70 }
.zone.Green { background:#e0f4e7; color:#125133 }
.zone.Yellow { background:#fff1c9; color:#664d00 }
.zone.Red { background:#fbe7e5; color:#832a22 }
.corr { list-style:none; margin:9px 0 13px; padding:0; max-width:670px }
.corr li { display:grid; grid-template-columns:136px minmax(40px,1fr) 50px; gap:9px; align-items:center; padding:5px 0; font-size:.91rem }
.bar { border-radius:3px; height:12px; background:#e7eeeb; overflow:hidden }
.bar span { display:block; height:100%; background:var(--teal); border-radius:3px }
.audit { padding:0 0 0 17px; margin:10px 0; font-size:.87rem; max-height:200px; overflow:auto }
.audit li { padding:4px 1px; overflow-wrap:anywhere }
code { font-family:ui-monospace,Consolas,monospace; font-size:.88em }
details { margin:12px 0; border-top:1px solid var(--line); padding-top:8px }
summary { color:var(--teal-dark); font-weight:680; cursor:pointer }
@media(max-width:880px) { .layout { grid-template-columns:1fr } .side { display:grid; grid-template-columns:1fr 1fr; gap:12px } .side-section { margin:0 } .stage { min-height:0 } }
@media(max-width:580px) { .hero-inner,main { width:calc(100% - 24px) } .hero-inner { align-items:start; flex-direction:column; gap:12px } .hero { padding-bottom:53px } .steps { padding:7px; gap:5px } .steps button { padding:5px 8px; font-size:.85rem } .stage { padding:17px 13px } .paging { padding:10px 11px } .side { grid-template-columns:1fr } .metric { padding:8px } .metric span { font-size:.75rem } .diagram li { grid-template-columns:1fr; gap:0 } .corr li {grid-template-columns:104px 1fr 44px;font-size:.82rem} }
@media print { .hero { background:white; color:#132331; padding:3px 0 15px } .hero p:last-child,.kicker {color:#354e5d} .demo-badge {color:#523b08} main { width:100%; margin:0 } .side,.steps,.paging {display:none} .layout {display:block} .panel {box-shadow:none} }
</style>
</head>
<body>
<header class="hero">
  <div class="hero-inner">
    <div><p class="kicker">ATFB · Group 10 · Session 8</p><h1>Live demo Agent Track</h1>
    <p>Measure volatility and evaluate risk forecasts for the indices of five sectors in Vietnam.</p></div>
    <div class="demo-badge" id="surface-status">Draft pending approval</div>
  </div>
</header>
<main>
<div class="layout">
  <article class="panel">
    <nav class="steps" id="steps" aria-label="Demo screens"></nav>
    <section id="stage" class="stage" aria-labelledby="stage-title" tabindex="-1"></section>
    <div class="paging"><button id="previous" type="button">← Previous</button><span class="progress" id="progress" aria-live="polite"></span><button id="next" type="button">Next →</button></div>
  </article>
  <aside class="side" aria-label="Presentation and rerun guide">
    <div class="side-section">
      <p id="timing" class="time"></p>
      <h3>Suggested narration (2 min)</h3>
      <p id="cue"></p>
    </div>
    <div class="side-section">
      <h3>Rerun in Terminal</h3>
      <p>Open Terminal in the extracted folder and install the libraries in <code>requirements.txt</code> first.</p>
      <div class="command"><code class="code-box" id="rerun">python agent_track/multi_agent_risk.py --inject-normal</code><button type="button" data-copy="rerun">Copy demo command</button></div>
      <p>Open <code>agent_track/run/trace.jsonl</code> to review the checking and revision rounds. This page reads the embedded results and works offline.</p>
      <details><summary>Update demo page</summary><p>After rerunning the script, recreate the HTML file from the new results.</p>
      <code class="code-box">python agent_track/build_live_demo.py</code>
      <p>To keep the comparison with the clean run, run the following two commands.</p>
      <code class="code-box">python agent_track/multi_agent_risk.py --run-dir agent_track/run_clean
python agent_track/build_live_demo.py --baseline-dir agent_track/run_clean</code></details>
    </div>
  </aside>
</div>
<footer class="foot">Demo data from <a href="agent_track/run/results.json">results.json</a> · <a href="agent_track/run/trace.jsonl">trace.jsonl</a> · <a href="agent_track/run/report_draft.md">report_draft.md</a></footer>
<noscript><p>Enable JavaScript in your browser to navigate through the screens and read the results in this file.</p></noscript>
</main>
<script type="application/json" id="run-data">__RUN_DATA__</script>
<script>
"use strict";
const evidence = JSON.parse(document.querySelector("#run-data").textContent);
const results = evidence.run.results;
const audit = evidence.run.audit;
const baseline = evidence.baseline?.results;
const dataset = results.dataset || results.data || {};
const configuration = results.config || {};
const forecasts = results.forecasts || [];
const models = results.best_model || results.models?.selected || {};
const dependence = results.dependence || {};
const backtests = results.backtests || [];
const review = results.review || {};
const history = results.revision_history || [];
const checks = results.critic_checks || [];
const issues = results.critic_issues || [];
const stage = document.querySelector("#stage");
const nav = document.querySelector("#steps");
const format = (n, digits = 0) => n == null || n === "" || !Number.isFinite(Number(n)) ? "—" : Number(n).toLocaleString("vi-VN", { maximumFractionDigits:digits });
const escapeHtml = (text) => String(text ?? "—").replace(/[&<>"']/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const date = (s) => typeof s === "string" && /^\d{4}-\d{2}-\d{2}/.test(s) ? s.slice(0,10).split("-").reverse().join("/") : escapeHtml(s);
const objectRows = (value) => Array.isArray(value) ? value : Object.values(value || {});
const risks = objectRows(backtests);
const sectors = (Array.isArray(dataset.sectors) ? dataset.sectors : configuration.sectors) || [...new Set(risks.map(x => x.sector))];
const sampleRows = objectRows(results.model_sample);
const sample = sampleRows.find(x => x.sector === "Banks L1") || sampleRows[0] || {};
const statuses = {approved:"User approved", pending:"Draft pending approval", rejected:"User requested revision", draft:"Draft pending approval", blocked:"Awaiting processing"};
const reviewStatus = typeof review === "string" ? review : (review.status || review.decision || "pending");
document.querySelector("#surface-status").textContent = statuses[reviewStatus] || "Status in trace";
let sector = sectors.includes("Banks L1") ? "Banks L1" : sectors[0];
const levels = [...new Set(risks.map(x => Number(x.confidence_pct)).filter(Number.isFinite))].sort((a,b) => b - a);
let level = levels[0];
let current = 0;
function title(step, heading, text) {
  return '<p class="step-name">' + step + '</p><h2 id="stage-title">' + heading + '</h2><p class="lead">' + text + '</p>';
}
function metric(n,label,digits=0) {
  return '<div class="metric"><strong>' + format(n,digits) + '</strong><span>' + label + '</span></div>';
}
function highlight(title,text,type="") {
  return '<div class="callout ' + type + '"><h3>' + title + '</h3><p>' + text + '</p></div>';
}
function dataPanel() {
  const total = dataset.return_n ?? dataset.n_returns ?? dataset.n ?? (sample.train_n + sample.test_n);
  const train = dataset.train_n ?? sample.train_n;
  const nTest = dataset.test_n ?? dataset.n_test ?? sample.test_n;
  const starts = dataset.train_start || dataset.first_date || sample.train_start;
  const ends = dataset.last_date || dataset.test_end || sample.test_end;
  const trainEnd = dataset.train_last_date || dataset.train_end || sample.train_end;
  const testStart = dataset.test_first_date || dataset.test_start || sample.test_start;
  const win = configuration.window ?? configuration.max_window ?? configuration.rolling_window ?? sample.rolling_window_n;
  const refit = configuration.refit ? " Parameters are refitted every " + format(configuration.refit) + " observations." : "";
  return title("Data and Sample", "From Closing Prices to the Test Period", "DataAgent reads the FiinPro X Excel dataset, matches dates with complete index data, and calculates returns from consecutive closing prices.")
    + '<div class="metrics">' + metric(total,"Returns per Sector") + metric(train,"Training Observations") + metric(nTest,"Test Observations") + '</div>'
    + '<ul class="pills" aria-label="Indices">' + sectors.map(x=>'<li>' + escapeHtml(x) + '</li>').join("") + '</ul>'
    + '<p>Return sample from <strong>' + date(starts) + '</strong> to <strong>' + date(ends) + '</strong>. The last training date is <strong>' + date(trainEnd) + '</strong>. The test sample begins <strong>' + date(testStart) + '</strong>.</p>'
    + highlight("Forecasting Before Observing Outcomes", "Each forecast uses data up to the preceding observation. The rolling window contains " + format(win) + " observations." + refit);
}
function decisionsPanel() {
  const agents = [
    ["DataAgent","Read and clean data for the five sector indices."],
    ["EDAAgent","Examine distribution tails and volatility clusters before recommending models."],
    ["ModelAgent","Compare BIC and persistence in the training sample."],
    ["DependenceAgent","Read and validate the group’s VAR, Granger, and DCC results."],
    ["RiskAgent","Compare VaR, ES, and backtesting results over the test observations."],
    ["CriticAgent","Review the evidence, detect violations, and request revisions."],
    ["ReporterAgent","Generate a draft from the validated results."]
  ];
  return title("Design", "Each Agent Has a Specific Task", "The Orchestrator schedules the workflow. Agents exchange results through shared data storage, and each write is recorded with a hash.")
    + '<ul class="diagram">' + agents.map(([a,b])=>'<li><strong>' + a + '</strong><span>' + b + '</span></li>').join("") + '</ul>';
}
function resultPanel() {
  return title("VaR and ES", "Reading Risk Forecast Results", "When the realized loss exceeds the VaR threshold, RiskAgent records an exceedance. The expected number is the number of exceedances implied by the confidence level.")
    + '<div class="toolbar"><label>Sector <select id="sector">' + sectors.map(x=>'<option ' + (x===sector?"selected":"") + '>' + escapeHtml(x) + '</option>').join("") + '</select></label>'
    + '<label>Confidence Level <select id="level">' + levels.map(x=>'<option value="' + x + '" ' + (x===level?"selected":"") + '>' + format(x,1) + '%</option>').join("") + '</select></label></div><div id="risk-result"></div>';
}
function renderRisk() {
  const div = document.querySelector("#risk-result");
  const rows = risks.filter(row => row.sector === sector && Number(row.confidence_pct) === Number(level));
  const choice = models[sector] || {};
  const chosen = rows.find(row => row.selected_by_model_agent === true || row.model === choice.model);
  const latest = forecasts.find(row=>row.sector===sector && Number(row.confidence_pct)===Number(level) && row.model===chosen?.model);
  let html = chosen ? '<div class="metrics">' + metric(chosen.hits,"Exceedances · " + escapeHtml(chosen.model)) + metric(chosen.expected_hits,"Expected Exceedances",2) + metric(chosen.cc_p,"p-value CC",3) + '</div>' : "";
  if (latest) html += '<p class="note">Forecast for the observation dated ' + date(latest.last_date) + ' from the model selected by BIC in the training sample <strong>VaR ' + format(latest.last_var_pct,2) + '% · ES ' + format(latest.last_es_pct,2) + '%</strong>.</p>';
  html += '<div class="table-wrap" role="region" aria-label="Backtesting table" tabindex="0"><table><caption>Backtesting by sector and confidence level</caption><thead><tr><th scope="col">Model</th><th scope="col">Exceedances</th><th scope="col">p UC</th><th scope="col">p IND</th><th scope="col">p CC</th><th scope="col">FZ0</th><th scope="col">Basel</th></tr></thead><tbody>';
  const zoneName = {Green:"Green",Yellow:"Yellow",Red:"Red"};
  for (const row of rows) {
    const zone = zoneName[row.basel_250_zone];
    html += '<tr' + (row === chosen ? ' class="chosen"' : "") + '><td>' + escapeHtml(row.model) + '</td><td>' + format(row.hits) + '</td><td>' + format(row.uc_p,3) + '</td><td>' + format(row.ind_p,3) + '</td><td>' + format(row.cc_p,3) + '</td><td>' + format(row.fz0_loss,3) + '</td><td>' + (zone ? '<span class="zone ' + row.basel_250_zone + '">' + zone + '</span>' : "—") + '</td></tr>';
  }
  html += '</tbody></table></div><p class="note">UC tests the frequency of VaR exceedances. IND tests whether exceedances cluster. CC combines both tests. FZ0 jointly scores VaR and ES; lower values are better on the same sample. The Basel traffic-light system applies to the final 250 observations at the 99% level.</p>';
  div.innerHTML = rows.length ? html : '<p>No backtesting rows are available for this filter.</p>';
}
function dependencePanel() {
  const names = {"Pre-COVID":"Pre-COVID-19","Early COVID-19":"Early COVID-19","Late-2022 financial stress":"Late 2022"};
  const rows = objectRows(dependence.regime_summary);
  const bars = rows.map(row => {
    const value = Number(row["Banks L1 / Real Estate L2"]);
    if (!Number.isFinite(value)) return "";
    return '<li><span>' + escapeHtml(names[row.regime] || row.regime) + '</span><div class="bar" aria-hidden="true"><span style="width:' + Math.min(100, Math.max(0, value * 100)) + '%"></span></div><strong>' + format(value,3) + '</strong></li>';
  }).join("");
  return title("Intersectoral Dependence", "How Closely Do Banking and Real Estate Move Together?", "DependenceAgent presents the DCC results. A higher coefficient indicates that returns in the two sectors tend to move more closely together during the corresponding period.")
    + (bars ? '<h3>Average DCC Correlation by Period</h3><ul class="corr">' + bars + '</ul><p class="note">The bar scale ranges from 0 to 1.</p>' : '<p>See the DCC table in <code>results.json</code>.</p>')
    + highlight("Interpret Alongside the VAR Test", "Correlation describes the degree of co-movement. VAR and Granger tests examine whether the history of one sector adds predictive information for another. Additional evidence is needed to establish an economic causal relationship.");
}
function criticPanel() {
  const rev = audit.filter(x=>["revision","revision_request","revision_completed","revision_started"].includes(x.event));
  const first = rev[0]?.detail || {};
  const dispatches = audit.filter(x=>x.event === "dispatch");
  const hashed = audit.filter(x=>x.event === "write" && x.key === "best_model" && x.hash);
  const checkRows = objectRows(checks);
  let comparison = "";
  if (baseline?.best_model) {
    const savedRows = objectRows(baseline.backtests);
    const fields = ["sector","model","confidence_pct","hits","expected_hits","uc_p","ind_p","cc_p","quantile_loss","fz0_loss","basel_250_zone"];
    const mapRows = (rows) => rows.map(x=>fields.map(field=>x[field] ?? null)).sort((a,b)=>JSON.stringify(a.slice(0,3)).localeCompare(JSON.stringify(b.slice(0,3))));
    const same = JSON.stringify(mapRows(savedRows)) === JSON.stringify(mapRows(risks));
    comparison = '<p class="note">Compared with the clean run, the main backtesting statistics after revision ' + (same ? "match." : "differ. Compare them using the JSON tables.") + '</p>';
  }
  const iteration = history[0] || {};
  const issue = iteration.issues?.[0] || {};
  const summaryText = typeof first === "string" ? first : first.message || first.msg || first.reason || issue.message;
  const affected = Object.keys(iteration.before_models || {}).find(label=>iteration.before_models[label]!==iteration.after_models?.[label]);
  const demonstrationLevel = levels[0];
  const mainRow = (rows) => rows?.find(row=>row.sector === affected && Number(row.confidence_pct) === demonstrationLevel);
  const before = mainRow(iteration.before_primary);
  const after = mainRow(iteration.after_primary);
  const correction = before && after ? '<div class="table-wrap" role="region" aria-label="Results Before and After Revision" tabindex="0"><table><caption>' + escapeHtml(affected) + ' · VaR ' + format(demonstrationLevel) + '%</caption><thead><tr><th scope="col">Run</th><th scope="col">Model</th><th scope="col">Exceedances</th><th scope="col">Average VaR</th><th scope="col">Average ES</th></tr></thead><tbody>'
    + [["Before revision",before],["After revision",after]].map(([label,row])=>'<tr><td>' + label + '</td><td>' + escapeHtml(row.model) + '</td><td>' + format(row.hits) + '</td><td>' + format(row.mean_var_pct,2) + '%</td><td>' + format(row.mean_es_pct,2) + '%</td></tr>').join("")
    + '</tbody></table></div>' : "";
  const targets = [...new Set(risks.filter(x => x.selected_by_model_agent).map(x => x.model))].join(", ");
  const count = history.length || rev.filter(x=>x.event === "revision").length || rev.length;
  const warnings = issues.filter(row=>row.severity === "warning");
  const scenario = configuration.inject_normal
    ? "The demonstration run deliberately includes the Normal distribution as a selection to test whether the critic agent detects the inconsistency with the evidence of heavy tails."
    : "The critic agent compares models and forecasts against the training evidence and test schedule.";
  return title("Review and Approval", "Critic Sends Work Back When an Error Is Detected", scenario)
    + (count ? highlight(format(count) + " recorded revision rounds", "Critic requests a change from Normal to Student-t. ModelAgent updates the selection, RiskAgent recalculates the dependent components, and CriticAgent checks the results again.", "warning") : highlight("Revision Log", "The packaged run contains no revision events. Run the demonstration command to record the workflow.", "warning"))
    + correction
    + (summaryText ? '<p class="note">Message in trace <code>' + escapeHtml(summaryText) + '</code></p>' : "")
    + (targets ? '<p class="note">Models selected by sector after revision <strong>' + escapeHtml(targets) + '</strong>.</p>' : "")
    + comparison
    + (warnings.length ? '<details><summary>' + format(warnings.length) + ' remaining warnings</summary><ul class="audit">' + warnings.map(row=>'<li>' + escapeHtml(row.sectors.join(", ")) + ' · ' + escapeHtml(row.message) + '</li>').join("") + '</ul></details>' : "")
    + (checkRows.length ? '<details><summary>' + format(checkRows.length) + ' Critic checks</summary><ul class="audit">' + checkRows.map(row=>'<li>' + escapeHtml(typeof row==="string" ? row : row.message || row.id) + ({pass:" · Pass",warning:" · Warning",error:" · Needs revision"}[row.status] || "") + '</li>').join("") + '</ul></details>' : "")
    + '<details><summary>Orchestration log · ' + format(evidence.run.trace_count) + ' total entries</summary><ol class="audit">' + dispatches.map(row=>'<li><code>' + escapeHtml(row.detail?.agent ?? row.agent) + '</code>' + (row.detail?.reason ? ' · ' + escapeHtml(row.detail.reason) : '') + '</li>').join("") + '</ol>'
    + (hashed.length ? '<p class="note">Hashes of <code>best_model</code> ' + hashed.map(row=>'<code>' + escapeHtml(row.hash.slice(0,12)) + '</code>').join(" → ") + '</p>' : '') + '</details>'
    + highlight("Human Approval Step", (statuses[reviewStatus] || "See status in the trace") + ". The reviewer reads the draft and records the decision in Terminal.");
}
const stages = [
  {label:"Data", time:"0:00–0:22", narrate:"The team reads closing prices for the relevant sector indices. The first part is used to select and estimate models. The remaining observations are held out for forecast evaluation.", body:dataPanel},
  {label:"Agents", time:"0:22–0:40", narrate:"Each agent performs its assigned task within its granted permissions. All figures are generated by Python tools, and the flow of results is recorded in the audit log.", body:decisionsPanel},
  {label:"VaR and ES", time:"0:40–1:12", narrate:"Try changing the sector or confidence level. VaR is the loss threshold. ES measures the average severity in the loss tail. The table checks both the number of exceedances and their clustering.", body:resultPanel},
  {label:"Correlation", time:"1:12–1:31", narrate:"For the Banking and Real Estate pair, examine how correlation changes across the three periods. This provides evidence of co-movement.", body:dependencePanel},
  {label:"Critic and Approval", time:"1:31–2:00", narrate:"The team deliberately tests the Normal selection. Open the revision log to see the orchestrator call ModelAgent, RiskAgent, and then CriticAgent again. The draft is then sent to the reviewer.", body:criticPanel}
];
function openStage(index, focus=false) {
  current = Math.max(0,Math.min(index,stages.length-1));
  const page = stages[current];
  [...nav.children].forEach((item,i)=>{
    if(i===current) item.setAttribute("aria-current","step");
    else item.removeAttribute("aria-current");
  });
  stage.innerHTML = page.body();
  document.querySelector("#timing").textContent=page.time;
  document.querySelector("#cue").textContent=page.narrate;
  document.querySelector("#progress").textContent="Màn " + (current+1) + " / " + stages.length;
  document.querySelector("#previous").disabled=current===0;
  document.querySelector("#next").disabled=current===stages.length-1;
  if (current===2) {
    renderRisk();
    document.querySelector("#sector").addEventListener("change",e=>{sector=e.target.value;renderRisk()});
    document.querySelector("#level").addEventListener("change",e=>{level=Number(e.target.value);renderRisk()});
  }
  if(focus) stage.focus({preventScroll:true});
}
stages.forEach((item,i)=>{
  const button=document.createElement("button"); button.type="button"; button.textContent=item.label;
  button.addEventListener("click",()=>openStage(i,true)); nav.appendChild(button);
});
document.querySelector("#previous").addEventListener("click",()=>openStage(current-1,true));
document.querySelector("#next").addEventListener("click",()=>openStage(current+1,true));
document.querySelector("[data-copy]").addEventListener("click", async (e)=>{
  const button=e.currentTarget;
  const code=document.getElementById(button.dataset.copy);
  try { await navigator.clipboard.writeText(code.textContent);button.textContent="Copied"; }
  catch {
    const range=document.createRange(); range.selectNodeContents(code);
    const selection=window.getSelection(); selection.removeAllRanges(); selection.addRange(range);
    button.textContent="Selected · press Ctrl+C";
  }
});
openStage(0);
</script>
</body>
</html>
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, default=ROOT / "agent_track" / "run")
    parser.add_argument("--baseline-dir", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / "LIVE_DEMO.html")
    args = parser.parse_args()
    build(args.run_dir, args.baseline_dir, args.output)
