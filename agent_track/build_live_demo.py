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
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<title>Live demo Agent Track · ATFB Nhóm 10</title>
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
    <div><p class="kicker">ATFB · Nhóm 10 · Session 8</p><h1>Live demo Agent Track</h1>
    <p>Đo biến động và kiểm tra dự báo rủi ro cho chỉ số của năm ngành tại Việt Nam.</p></div>
    <div class="demo-badge" id="surface-status">Bản nháp chờ duyệt</div>
  </div>
</header>
<main>
<div class="layout">
  <article class="panel">
    <nav class="steps" id="steps" aria-label="Các màn demo"></nav>
    <section id="stage" class="stage" aria-labelledby="stage-title" tabindex="-1"></section>
    <div class="paging"><button id="previous" type="button">← Trước</button><span class="progress" id="progress" aria-live="polite"></span><button id="next" type="button">Tiếp →</button></div>
  </article>
  <aside class="side" aria-label="Hướng dẫn trình bày và chạy lại">
    <div class="side-section">
      <p id="timing" class="time"></p>
      <h3>Gợi ý nói trong 2 phút</h3>
      <p id="cue"></p>
    </div>
    <div class="side-section">
      <h3>Chạy lại trong Terminal</h3>
      <p>Mở Terminal tại thư mục vừa giải nén và cài các thư viện trong <code>requirements.txt</code> trước.</p>
      <div class="command"><code class="code-box" id="rerun">python agent_track/multi_agent_risk.py --inject-normal</code><button type="button" data-copy="rerun">Sao chép lệnh demo</button></div>
      <p>Mở <code>agent_track/run/trace.jsonl</code> để đối chiếu lượt kiểm tra và lượt sửa. Trang này đọc kết quả đã nhúng sẵn và hoạt động offline.</p>
      <details><summary>Cập nhật trang demo</summary><p>Sau khi chạy lại kịch bản, tạo lại file HTML từ kết quả mới.</p>
      <code class="code-box">python agent_track/build_live_demo.py</code>
      <p>Để giữ phần so sánh với lượt chạy sạch, chạy thêm hai lệnh bên dưới.</p>
      <code class="code-box">python agent_track/multi_agent_risk.py --run-dir agent_track/run_clean
python agent_track/build_live_demo.py --baseline-dir agent_track/run_clean</code></details>
    </div>
  </aside>
</div>
<footer class="foot">Nguồn của demo <a href="agent_track/run/results.json">results.json</a> · <a href="agent_track/run/trace.jsonl">trace.jsonl</a> · <a href="agent_track/run/report_draft.md">report_draft.md</a></footer>
<noscript><p>Bật JavaScript trong trình duyệt để chuyển các màn và đọc kết quả trong file này.</p></noscript>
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
const statuses = {approved:"Người dùng đã duyệt", pending:"Bản nháp chờ duyệt", rejected:"Người dùng yêu cầu sửa", draft:"Bản nháp chờ duyệt", blocked:"Đang chờ xử lý"};
const reviewStatus = typeof review === "string" ? review : (review.status || review.decision || "pending");
document.querySelector("#surface-status").textContent = statuses[reviewStatus] || "Xem trạng thái trong trace";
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
  const refit = configuration.refit ? " Tham số được ước lượng lại mỗi " + format(configuration.refit) + " phiên." : "";
  return title("Nguồn và mẫu", "Từ giá đóng cửa đến ngày kiểm tra", "DataAgent đọc bộ Excel FiinPro X, ghép các ngày có đủ chỉ số và tính lợi suất từ hai giá đóng cửa liên tiếp.")
    + '<div class="metrics">' + metric(total,"Lợi suất mỗi ngành") + metric(train,"Phiên huấn luyện") + metric(nTest,"Phiên kiểm tra") + '</div>'
    + '<ul class="pills" aria-label="Các chỉ số">' + sectors.map(x=>'<li>' + escapeHtml(x) + '</li>').join("") + '</ul>'
    + '<p>Mẫu lợi suất từ <strong>' + date(starts) + '</strong> đến <strong>' + date(ends) + '</strong>. Ngày huấn luyện cuối là <strong>' + date(trainEnd) + '</strong>. Mẫu kiểm tra bắt đầu <strong>' + date(testStart) + '</strong>.</p>'
    + highlight("Dự báo trước giờ biết kết quả", "Mỗi dự báo dùng dữ liệu đến phiên liền trước. Cửa sổ trượt có " + format(win) + " phiên." + refit);
}
function decisionsPanel() {
  const agents = [
    ["DataAgent","Đọc và làm sạch dữ liệu năm chỉ số ngành."],
    ["EDAAgent","Xem đuôi phân phối và cụm biến động trước khi gợi ý mô hình."],
    ["ModelAgent","So sánh BIC và độ bền trong mẫu huấn luyện."],
    ["DependenceAgent","Đọc và kiểm tra kết quả VAR, Granger và DCC của nhóm."],
    ["RiskAgent","So sánh VaR, ES và kết quả backtest trên các phiên kiểm tra."],
    ["CriticAgent","Đọc bằng chứng, phát hiện vi phạm và yêu cầu sửa."],
    ["ReporterAgent","Dựng bản nháp từ kết quả đã kiểm tra."]
  ];
  return title("Thiết kế", "Mỗi tác tử có một nhiệm vụ", "Orchestrator xếp lịch. Các tác tử chuyển kết quả qua vùng dữ liệu chung và mỗi lần ghi được lưu kèm mã băm.")
    + '<ul class="diagram">' + agents.map(([a,b])=>'<li><strong>' + a + '</strong><span>' + b + '</span></li>').join("") + '</ul>';
}
function resultPanel() {
  return title("VaR và ES", "Đọc kết quả dự báo rủi ro", "Khi mức lỗ thực vượt ngưỡng VaR, RiskAgent ghi nhận một lần vượt. Kỳ vọng là số lần vượt theo mức tin cậy.")
    + '<div class="toolbar"><label>Ngành <select id="sector">' + sectors.map(x=>'<option ' + (x===sector?"selected":"") + '>' + escapeHtml(x) + '</option>').join("") + '</select></label>'
    + '<label>Mức tin cậy <select id="level">' + levels.map(x=>'<option value="' + x + '" ' + (x===level?"selected":"") + '>' + format(x,1) + '%</option>').join("") + '</select></label></div><div id="risk-result"></div>';
}
function renderRisk() {
  const div = document.querySelector("#risk-result");
  const rows = risks.filter(row => row.sector === sector && Number(row.confidence_pct) === Number(level));
  const choice = models[sector] || {};
  const chosen = rows.find(row => row.selected_by_model_agent === true || row.model === choice.model);
  const latest = forecasts.find(row=>row.sector===sector && Number(row.confidence_pct)===Number(level) && row.model===chosen?.model);
  let html = chosen ? '<div class="metrics">' + metric(chosen.hits,"Lần vượt · " + escapeHtml(chosen.model)) + metric(chosen.expected_hits,"Lần vượt kỳ vọng",2) + metric(chosen.cc_p,"p-value CC",3) + '</div>' : "";
  if (latest) html += '<p class="note">Dự báo cho phiên ' + date(latest.last_date) + ' của mô hình được chọn theo BIC trong mẫu huấn luyện <strong>VaR ' + format(latest.last_var_pct,2) + '% · ES ' + format(latest.last_es_pct,2) + '%</strong>.</p>';
  html += '<div class="table-wrap" role="region" aria-label="Bảng backtest" tabindex="0"><table><caption>Backtest theo ngành và mức tin cậy</caption><thead><tr><th scope="col">Mô hình</th><th scope="col">Lần vượt</th><th scope="col">p UC</th><th scope="col">p IND</th><th scope="col">p CC</th><th scope="col">FZ0</th><th scope="col">Basel</th></tr></thead><tbody>';
  const zoneName = {Green:"Xanh",Yellow:"Vàng",Red:"Đỏ"};
  for (const row of rows) {
    const zone = zoneName[row.basel_250_zone];
    html += '<tr' + (row === chosen ? ' class="chosen"' : "") + '><td>' + escapeHtml(row.model) + '</td><td>' + format(row.hits) + '</td><td>' + format(row.uc_p,3) + '</td><td>' + format(row.ind_p,3) + '</td><td>' + format(row.cc_p,3) + '</td><td>' + format(row.fz0_loss,3) + '</td><td>' + (zone ? '<span class="zone ' + row.basel_250_zone + '">' + zone + '</span>' : "—") + '</td></tr>';
  }
  html += '</tbody></table></div><p class="note">UC kiểm tra tần suất vượt VaR. IND kiểm tra các lần vượt có dồn cụm. CC kết hợp cả hai. FZ0 chấm VaR và ES cùng nhau, thấp hơn tốt hơn trên cùng mẫu. Đèn Basel áp dụng cho 250 phiên cuối ở mức 99%.</p>';
  div.innerHTML = rows.length ? html : '<p>Không có dòng backtest cho bộ lọc này.</p>';
}
function dependencePanel() {
  const names = {"Pre-COVID":"Trước COVID-19","Early COVID-19":"Đầu COVID-19","Late-2022 financial stress":"Cuối năm 2022"};
  const rows = objectRows(dependence.regime_summary);
  const bars = rows.map(row => {
    const value = Number(row["Banks L1 / Real Estate L2"]);
    if (!Number.isFinite(value)) return "";
    return '<li><span>' + escapeHtml(names[row.regime] || row.regime) + '</span><div class="bar" aria-hidden="true"><span style="width:' + Math.min(100, Math.max(0, value * 100)) + '%"></span></div><strong>' + format(value,3) + '</strong></li>';
  }).join("");
  return title("Tương tác liên ngành", "Ngân hàng và Bất động sản cùng nhịp tới đâu?", "DependenceAgent trình bày kết quả DCC. Hệ số cao hơn cho thấy lợi suất hai ngành có xu hướng lên xuống cùng nhau mạnh hơn trong giai đoạn tương ứng.")
    + (bars ? '<h3>Tương quan DCC trung bình theo giai đoạn</h3><ul class="corr">' + bars + '</ul><p class="note">Thang độ dài thanh từ 0 đến 1.</p>' : '<p>Xem bảng DCC trong <code>results.json</code>.</p>')
    + highlight("Đọc cùng kiểm định VAR", "Tương quan mô tả mức độ đồng biến. VAR và Granger kiểm tra liệu lịch sử của ngành này bổ sung khả năng dự báo ngành kia. Để xác định quan hệ nhân quả kinh tế cần thêm bằng chứng.");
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
    comparison = '<p class="note">So với lượt chạy sạch, các cột kiểm tra chính của backtest sau sửa ' + (same ? "trùng khớp." : "có khác biệt. So sánh theo bảng JSON.") + '</p>';
  }
  const iteration = history[0] || {};
  const issue = iteration.issues?.[0] || {};
  const summaryText = typeof first === "string" ? first : first.message || first.msg || first.reason || issue.message;
  const affected = Object.keys(iteration.before_models || {}).find(label=>iteration.before_models[label]!==iteration.after_models?.[label]);
  const demonstrationLevel = levels[0];
  const mainRow = (rows) => rows?.find(row=>row.sector === affected && Number(row.confidence_pct) === demonstrationLevel);
  const before = mainRow(iteration.before_primary);
  const after = mainRow(iteration.after_primary);
  const correction = before && after ? '<div class="table-wrap" role="region" aria-label="Kết quả trước và sau sửa" tabindex="0"><table><caption>' + escapeHtml(affected) + ' · VaR ' + format(demonstrationLevel) + '%</caption><thead><tr><th scope="col">Lượt chạy</th><th scope="col">Mô hình</th><th scope="col">Lần vượt</th><th scope="col">VaR bình quân</th><th scope="col">ES bình quân</th></tr></thead><tbody>'
    + [["Trước sửa",before],["Sau sửa",after]].map(([label,row])=>'<tr><td>' + label + '</td><td>' + escapeHtml(row.model) + '</td><td>' + format(row.hits) + '</td><td>' + format(row.mean_var_pct,2) + '%</td><td>' + format(row.mean_es_pct,2) + '%</td></tr>').join("")
    + '</tbody></table></div>' : "";
  const targets = [...new Set(risks.filter(x => x.selected_by_model_agent).map(x => x.model))].join(", ");
  const count = history.length || rev.filter(x=>x.event === "revision").length || rev.length;
  const warnings = issues.filter(row=>row.severity === "warning");
  const scenario = configuration.inject_normal
    ? "Lượt minh họa cố ý đưa vào lựa chọn Normal để thử xem tác tử kiểm tra có phát hiện mâu thuẫn với bằng chứng đuôi dày."
    : "Tác tử kiểm tra đối chiếu mô hình và dự báo với bằng chứng huấn luyện và lịch kiểm tra.";
  return title("Kiểm tra và duyệt", "Critic gửi lại việc khi phát hiện lỗi", scenario)
    + (count ? highlight(format(count) + " lượt sửa đã ghi", "Critic yêu cầu đổi từ Normal sang Student-t. ModelAgent sửa lựa chọn, RiskAgent tính lại phần phụ thuộc và CriticAgent kiểm tra lần nữa.", "warning") : highlight("Nhật ký sửa", "Bản chạy đóng gói chưa có sự kiện sửa. Chạy lệnh minh họa để ghi nhận đường xử lý.", "warning"))
    + correction
    + (summaryText ? '<p class="note">Thông điệp trong trace <code>' + escapeHtml(summaryText) + '</code></p>' : "")
    + (targets ? '<p class="note">Các mô hình được chọn theo ngành sau khi sửa <strong>' + escapeHtml(targets) + '</strong>.</p>' : "")
    + comparison
    + (warnings.length ? '<details><summary>' + format(warnings.length) + ' cảnh báo còn lại</summary><ul class="audit">' + warnings.map(row=>'<li>' + escapeHtml(row.sectors.join(", ")) + ' · ' + escapeHtml(row.message) + '</li>').join("") + '</ul></details>' : "")
    + (checkRows.length ? '<details><summary>' + format(checkRows.length) + ' kiểm tra của Critic</summary><ul class="audit">' + checkRows.map(row=>'<li>' + escapeHtml(typeof row==="string" ? row : row.message || row.id) + ({pass:" · Đạt",warning:" · Cảnh báo",error:" · Cần sửa"}[row.status] || "") + '</li>').join("") + '</ul></details>' : "")
    + '<details><summary>Nhật ký điều phối · ' + format(evidence.run.trace_count) + ' dòng toàn bộ</summary><ol class="audit">' + dispatches.map(row=>'<li><code>' + escapeHtml(row.detail?.agent ?? row.agent) + '</code>' + (row.detail?.reason ? ' · ' + escapeHtml(row.detail.reason) : '') + '</li>').join("") + '</ol>'
    + (hashed.length ? '<p class="note">Mã băm các lần cập nhật <code>best_model</code> ' + hashed.map(row=>'<code>' + escapeHtml(row.hash.slice(0,12)) + '</code>').join(" → ") + '</p>' : '') + '</details>'
    + highlight("Bước duyệt của con người", (statuses[reviewStatus] || "Xem trạng thái trong trace") + ". Người phụ trách đọc bản nháp và ghi quyết định trong Terminal.");
}
const stages = [
  {label:"Dữ liệu", time:"0:00–0:22", narrate:"Nhóm đọc giá đóng cửa theo đúng chỉ số ngành. Phần đầu để chọn và ước lượng mô hình. Phần sau giữ riêng để kiểm tra dự báo.", body:dataPanel},
  {label:"Các tác tử", time:"0:22–0:40", narrate:"Các tác tử làm từng phần theo quyền được cấp. Mọi số liệu do công cụ Python tạo và đường đi của kết quả nằm trong nhật ký.", body:decisionsPanel},
  {label:"VaR và ES", time:"0:40–1:12", narrate:"Thử đổi ngành hoặc mức tin cậy. VaR là ngưỡng lỗ. ES đo độ nặng trung bình ở đuôi lỗ. Bảng kiểm tra cả số lần vượt lẫn sự dồn cụm.", body:resultPanel},
  {label:"Tương quan", time:"1:12–1:31", narrate:"Với cặp Ngân hàng và Bất động sản, xem tương quan chuyển thế nào giữa ba giai đoạn. Đây là bằng chứng về đồng biến.", body:dependencePanel},
  {label:"Critic và duyệt", time:"1:31–2:00", narrate:"Nhóm cố ý thử lựa chọn Normal. Mở dòng sửa để thấy người điều phối gọi lại ModelAgent, RiskAgent rồi CriticAgent. Bản nháp được chuyển cho người duyệt.", body:criticPanel}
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
  try { await navigator.clipboard.writeText(code.textContent);button.textContent="Đã sao chép"; }
  catch {
    const range=document.createRange(); range.selectNodeContents(code);
    const selection=window.getSelection(); selection.removeAllRanges(); selection.addRange(range);
    button.textContent="Đã chọn · nhấn Ctrl+C";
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
