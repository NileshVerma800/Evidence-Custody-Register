import os

from .errors import EvidenceFileError
from .services import now_text


def build_custody_report(register, evidence_id):
    item = register.get_evidence(evidence_id)
    case = register.get_case(item.case_id)
    events, problems = register.events_for(item.evidence_id)
    try:
        ok, _, current = register.verify_evidence(item.evidence_id)
        hash_line = "MATCH" if ok else f"MISMATCH (current {current})"
    except EvidenceFileError as e:
        hash_line = f"NOT CHECKED - {e}"

    lines = [
        "CUSTODY REPORT",
        f"Generated: {now_text()}",
        "",
        f"Case: {case}",
        f"Evidence: {item.evidence_id}",
        f"Original filename: {item.original_filename}",
        f"File size: {item.file_size} bytes",
        f"Recorded SHA-256: {item.sha256}",
        f"Registered at: {item.registered_at}",
        f"Hash check now: {hash_line}",
        "",
        "Custody events:",
    ]
    if events:
        for n, e in enumerate(events, start=1):
            lines.append(f"  {n}. {e}")
    else:
        lines.append("  none recorded")
    lines.append("")
    lines.append(f"Current holder: {events[-1].receiver if events else 'not transferred yet'}")
    lines.append("Log integrity: " + ("OK" if not problems else "; ".join(problems)))
    lines.append("")
    lines.append("Note: a matching hash shows the file content has not changed since registration.")
    lines.append("It does not prove who handled the item or that it was lawfully collected.")
    return "\n".join(lines)


def save_report(register, evidence_id, out_dir="reports"):
    text = build_custody_report(register, evidence_id)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"custody_{evidence_id.strip().upper()}.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text + "\n")
    return text, path
