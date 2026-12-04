"""Render and verify reports derived from the shared numerical results."""

import json
import os
from pathlib import Path
import tempfile
from datetime import datetime, timezone

from .blackboard import canonical_json, json_value, text_digest


def _number(value, digits=3):
    return "—" if value is None else f"{value:.{digits}f}"


def render_draft(res):
    dataset, options = res["dataset"], res["experiment"]
    lines = [
        "# Bản nháp Agent Track · Nhóm 10", "",
        "Bản nháp cho nhóm đối chiếu. Mọi số liệu bên dưới được lấy từ blackboard.",
        "Xem dữ liệu máy đọc trong `results.json` và dấu vết trong `trace.jsonl`.", "",
        "## Nguồn và thiết kế ngoài mẫu", "",
        "Các ngành FiinProX gồm " + ", ".join(dataset["sectors"]) + ".",
        f"{dataset['n']:,} phiên lợi suất đồng bộ từ {dataset['first_date']} đến {dataset['last_date']}. "
        f"Chia theo thời gian thành {dataset['train_n']:,} phiên huấn luyện và {dataset['test_n']:,} phiên kiểm tra. "
        f"Tập huấn luyện kết thúc {dataset['train_last_date']}. Dự báo đầu tiên là {dataset['test_first_date']}.",
        f"Cửa sổ {options['window']:,} phiên, ước lượng lại mỗi {options['refit']} phiên. "
        f"VaR và ES một phiên ở mức {' và '.join(str(n) + '%' for n in options['confidence_pct'])}.",
        f"Nguồn ước lượng và dự báo phương sai: {res['forecast_provenance']['source']}.", "",
        "## EDA và lựa chọn trên huấn luyện", "",
        "| Ngành | JB p | ARCH-LM p | Độ nhọn vượt chuẩn | Phân phối gợi ý | ARMA | Chọn theo BIC | BIC | Độ dai dẳng |",
        "|---|---:|---:|---:|---|---|---|---:|---:|",
    ]
    for row in res["eda"]:
        sector = row["sector"]
        rec = res["eda_recommendation"][sector]
        fit = res["best_model"][sector]
        lines.append(
            f"| {sector} | {row['jb_p']:.3g} | {row['arch_lm_p']:.3g} | "
            f"{_number(row['excess_kurtosis'])} | {rec['dist']} | {fit['mean_model']} | {fit['model']} | "
            f"{_number(fit['BIC'], 2)} | {_number(fit['persistence'], 4)} |"
        )
    dep = res["dependence"]
    var = dep["var_summary"][0]
    dcc = next(row for row in dep["dcc_fit"] if row["model"] == "DCC-GARCH-t")
    lines.extend([
        "", "## Tương tác liên ngành", "",
        f"Phân tích VAR({var['lag_reported']}) có bán kính phổ {_number(var['companion_spectral_radius'])}. "
        f"DCC cộng tham số tương quan được {_number(dcc['alpha_plus_beta'], 4)} "
        f"và tăng log-likelihood so với CCC {_number(dcc['gain_from_CCC'], 2)} điểm. "
        "Các thống kê mô tả mức liên hệ và khả năng dự báo giữa ngành.", "",
        "## VaR, ES và backtest ứng viên đã chọn", "",
        "| Ngành | Mô hình | Mức | VaR TB (%) | ES TB (%) | Số lần vượt | Kỳ vọng | UC p | IND p | CC p | Tổn thất phân vị | FZ0 | Basel |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ])
    summaries = {(row["sector"], row["model"], row["confidence_pct"]): row for row in res["forecasts"]}
    for row in res["backtests"]:
        if not row["selected_by_model_agent"]:
            continue
        level = row["confidence_pct"]
        summary = summaries[row["sector"], row["model"], level]
        lines.append(
            f"| {row['sector']} | {row['model']} | {level}% | {_number(summary['mean_var_pct'], 2)} | "
            f"{_number(summary['mean_es_pct'], 2)} | {row['hits']} | {_number(row['expected_hits'], 2)} | "
            f"{_number(row['uc_p'])} | {_number(row['ind_p'])} | {_number(row['cc_p'])} | "
            f"{_number(row['quantile_loss'], 4)} | {_number(row['fz0_loss'], 4)} | "
            f"{row['basel_250_zone'] or '—'} |"
        )
    lines.extend([
        "", "Bảng này hiển thị ứng viên đã chọn từ tập huấn luyện. Đọc tất cả phương pháp và hai mức tin cậy "
        "trong `backtests` của `results.json`. Basel chỉ tính cho VaR 99% trên 250 phiên cuối. "
        "Các kiểm định và điểm mất mát đánh giá dự báo ngoài mẫu.",
        "", "## Phản biện và sửa đổi", "",
    ])
    for revision in res["revision_history"]:
        lines.append(f"Vòng sửa {revision['round']} dùng lại khuyến nghị từ EDA, chọn ứng viên rồi chạy lại VaR/ES và backtest.")
        before, after = revision["before_models"], revision["after_models"]
        for sector in dataset["sectors"]:
            if before[sector] != after[sector]:
                lines.append(f"- {sector}: {before[sector]} → {after[sector]}.")
    if not res["revision_history"]:
        lines.append("Lần chạy này dùng khuyến nghị EDA ngay từ đầu.")
    lines.extend([
        "", "| Kiểm tra | Trạng thái | Nội dung |",
        "|---|---|---|",
    ])
    labels = {"pass": "Đạt", "warning": "Cảnh báo", "error": "Cần sửa"}
    for check in res["critic_checks"]:
        scope = f" Mục liên quan gồm {', '.join(check['sectors'])}." if check["sectors"] else ""
        lines.append(f"| `{check['id']}` | {labels[check['status']]} | {check['message']}{scope} |")
    lines.extend([
        "", "Giữ nguyên các cảnh báo backtest trong báo cáo. Thu thập thêm dữ liệu và thử thiết kế mới trên "
        "một mẫu độc lập nếu cần đánh giá lại nhóm kết quả bị bác bỏ.", "",
    ])
    return "\n".join(lines)


def _save(path, body):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                                     dir=path.parent, delete=False) as temp:
        temp.write(body)
        filename = temp.name
    try:
        os.replace(filename, path)
    finally:
        Path(filename).unlink(missing_ok=True)


def _save_json(path, content):
    _save(path, json.dumps(json_value(content), ensure_ascii=False, allow_nan=False, indent=2) + "\n")


def _trace_text(trace):
    return "".join(canonical_json(event) + "\n" for event in trace)


def _save_trace(run_dir, trace):
    _save(run_dir / "trace.jsonl", _trace_text(trace))


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def publish_run(run_dir, data, trace, draft=None):
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "report_final.md").unlink(missing_ok=True)
    if draft is None:
        (run_dir / "report_draft.md").unlink(missing_ok=True)
    else:
        data["review"] = {
            "status": "pending", "draft_sha256": text_digest(draft),
            "results_sha256": text_digest(canonical_json(data)),
            "initial_trace_events": len(trace), "trace_sha256": text_digest(_trace_text(trace)),
        }
        _save(run_dir / "report_draft.md", draft)
    _save_json(run_dir / "results.json", data)
    _save_trace(run_dir, trace)


def review_run(run_dir, decision):
    """Record an explicit human decision against the exact pending draft."""
    results = json.loads((run_dir / "results.json").read_text(encoding="utf-8"))
    if results["status"] != "complete":
        raise ValueError("Only a completed run may be reviewed.")
    review = results.pop("review")
    draft = (run_dir / "report_draft.md").read_text(encoding="utf-8")
    if review["draft_sha256"] != text_digest(draft) or review["results_sha256"] != text_digest(canonical_json(results)):
        raise ValueError("Draft or results changed after generation. Reproduce the pipeline before approving.")
    trace = [json.loads(row) for row in (run_dir / "trace.jsonl").read_text(encoding="utf-8").splitlines()]
    initial_events = review.get("initial_trace_events")
    if initial_events is not None and (
        initial_events > len(trace) or text_digest(_trace_text(trace[:initial_events])) != review["trace_sha256"]
    ):
        raise ValueError("The initial audit events differ from the saved audit hash. Reproduce the pipeline.")
    reporter_writes = [row for row in trace if row.get("event") == "write" and row.get("key") == "report"]
    completions = [row for row in trace if row.get("event") == "run_completed"]
    if (len(reporter_writes) != 1 or reporter_writes[0].get("hash") != review["draft_sha256"]
            or len(completions) != 1 or completions[0]["detail"]["results_sha256"] != review["results_sha256"]
            or any(row.get("sequence") != no for no, row in enumerate(trace, start=1))):
        raise ValueError("The audit trail differs from the draft or results. Reproduce the pipeline.")
    if decision == "approve" and any(issue["severity"] == "error" for issue in results["critic_issues"]):
        raise ValueError("Critic recorded an unresolved error. Resolve the error before approving.")

    status = "approved" if decision == "approve" else "rejected"
    review.update(status=status, decided_utc=_now(), method="explicit_cli_review")
    final_path = run_dir / "report_final.md"
    final = None
    if decision == "approve":
        final = "# Bản đã được người dùng duyệt · Nhóm 10\n" + draft.partition("\n")[2]
        final = final.replace("Bản nháp cho nhóm đối chiếu.", "Bản đã được duyệt từ bản nháp có dấu vết.", 1)
        review["final_sha256"] = text_digest(final)
    else:
        (run_dir / "report_final.md").unlink(missing_ok=True)
        review.pop("final_sha256", None)

    results["review"] = review
    trace.append({
        "sequence": len(trace) + 1, "elapsed_seconds": None, "agent": "Human", "event": "approval",
        "detail": {"status": status, "utc": review["decided_utc"], "draft_sha256": review["draft_sha256"]},
    })
    _save_json(run_dir / "results.json", results)
    _save_trace(run_dir, trace)
    if final is not None:
        _save(final_path, final)
    return status
