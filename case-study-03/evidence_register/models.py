from dataclasses import dataclass, asdict, fields

from .errors import StorageError


class Record:
    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data, position):
        names = [f.name for f in fields(cls)]
        if not isinstance(data, dict):
            raise StorageError(f"{cls.__name__} record {position} is not an object")
        missing = [n for n in names if n not in data]
        if missing:
            raise StorageError(f"{cls.__name__} record {position} is missing: {', '.join(missing)}")
        return cls(**{n: data[n] for n in names})


@dataclass
class Case(Record):
    case_id: str
    received_at: str
    submitted_by: str
    description: str

    def __str__(self):
        return f"{self.case_id} | received {self.received_at} | from {self.submitted_by} | {self.description}"


@dataclass
class EvidenceItem(Record):
    evidence_id: str
    case_id: str
    original_filename: str
    file_path: str
    file_size: int
    sha256: str
    registered_at: str

    def __str__(self):
        return (f"{self.evidence_id} (case {self.case_id}) | {self.original_filename} | "
                f"{self.file_size} bytes | SHA-256 {self.sha256}")


@dataclass
class CustodyEvent(Record):
    evidence_id: str
    giver: str
    receiver: str
    timestamp: str
    purpose: str
    prev_hash: str

    def __str__(self):
        return f"{self.timestamp} | {self.giver} -> {self.receiver} | {self.purpose}"
