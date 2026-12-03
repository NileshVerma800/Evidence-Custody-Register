import os
import re
from datetime import datetime

from .errors import DuplicateError, NotFoundError, ValidationError
from .hashing import sha256_file
from .models import Case, CustodyEvent, EvidenceItem
from .storage import EventLog, JsonStore

ID_PATTERN = re.compile(r"[A-Z0-9-]{3,20}")
INPUT_FORMAT = "%Y-%m-%d %H:%M"
STAMP_FORMAT = "%Y-%m-%d %H:%M:%S"


def now_text():
    return datetime.now().strftime(STAMP_FORMAT)


def required(value, field):
    value = (value or "").strip()
    if not value:
        raise ValidationError(f"{field} cannot be empty")
    return value


def clean_id(value, field):
    value = required(value, field).upper()
    if not ID_PATTERN.fullmatch(value):
        raise ValidationError(f"{field} must be 3-20 characters using letters, digits or '-'")
    return value


def parse_received(value):
    if not value or not value.strip():
        return now_text()
    try:
        moment = datetime.strptime(value.strip(), INPUT_FORMAT)
    except ValueError:
        raise ValidationError("Received date/time must look like 2026-11-20 14:30")
    if moment > datetime.now():
        raise ValidationError("Received date/time cannot be in the future")
    return moment.strftime(STAMP_FORMAT)


class Register:
    def __init__(self, data_dir="data"):
        self.data_dir = data_dir
        self.case_store = JsonStore(os.path.join(data_dir, "cases.json"))
        self.evidence_store = JsonStore(os.path.join(data_dir, "evidence.json"))
        self.log = EventLog(os.path.join(data_dir, "custody_events.jsonl"))

    def cases(self):
        return [Case.from_dict(d, i) for i, d in enumerate(self.case_store.load(), start=1)]

    def items(self):
        return [EvidenceItem.from_dict(d, i) for i, d in enumerate(self.evidence_store.load(), start=1)]

    def register_case(self, case_id, submitted_by, description, received_at=None):
        case_id = clean_id(case_id, "Case ID")
        case = Case(case_id, parse_received(received_at),
                    required(submitted_by, "Submitted by"), required(description, "Description"))
        cases = self.cases()
        if any(c.case_id == case_id for c in cases):
            raise DuplicateError(f"Case {case_id} already exists")
        cases.append(case)
        self.case_store.save([c.to_dict() for c in cases])
        return case

    def get_case(self, case_id):
        case_id = clean_id(case_id, "Case ID")
        for c in self.cases():
            if c.case_id == case_id:
                return c
        raise NotFoundError(f"No case with ID {case_id}")

    def register_evidence(self, evidence_id, case_id, file_path):
        evidence_id = clean_id(evidence_id, "Evidence ID")
        case = self.get_case(case_id)
        file_path = required(file_path, "File path")
        items = self.items()
        if any(i.evidence_id == evidence_id for i in items):
            raise DuplicateError(f"Evidence {evidence_id} already exists")
        digest = sha256_file(file_path)
        item = EvidenceItem(evidence_id, case.case_id, os.path.basename(file_path),
                            os.path.normpath(file_path), os.path.getsize(file_path), digest, now_text())
        items.append(item)
        self.evidence_store.save([i.to_dict() for i in items])
        return item

    def get_evidence(self, evidence_id):
        evidence_id = clean_id(evidence_id, "Evidence ID")
        for i in self.items():
            if i.evidence_id == evidence_id:
                return i
        raise NotFoundError(f"No evidence item with ID {evidence_id}")

    def evidence_for_case(self, case_id):
        case = self.get_case(case_id)
        return case, [i for i in self.items() if i.case_id == case.case_id]

    def events_for(self, evidence_id):
        events, problems = self.log.read_all()
        found = []
        for n, e in enumerate(events, start=1):
            if e.get("evidence_id") == evidence_id:
                found.append(CustodyEvent.from_dict(e, n))
        return found, problems

    def current_holder(self, evidence_id):
        events, _ = self.events_for(evidence_id)
        return events[-1].receiver if events else None

    def record_transfer(self, evidence_id, giver, receiver, purpose):
        item = self.get_evidence(evidence_id)
        giver = required(giver, "Giver")
        receiver = required(receiver, "Receiver")
        purpose = required(purpose, "Purpose")
        if giver.lower() == receiver.lower():
            raise ValidationError("Giver and receiver must be different people")
        holder = self.current_holder(item.evidence_id)
        if holder and holder.lower() != giver.lower():
            raise ValidationError(f"{item.evidence_id} is currently held by {holder}, not {giver}")
        event = CustodyEvent(item.evidence_id, giver, receiver, now_text(), purpose, self.log.last_hash())
        self.log.append(event.to_dict())
        return event

    def verify_evidence(self, evidence_id, file_path=None):
        item = self.get_evidence(evidence_id)
        current = sha256_file(file_path or item.file_path)
        return current == item.sha256, item.sha256, current

    def check_log(self):
        _, problems = self.log.read_all()
        return problems
