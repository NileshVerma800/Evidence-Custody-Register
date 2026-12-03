import json
import os
import tempfile

from .errors import StorageError
from .hashing import sha256_text

GENESIS = "0" * 64


class JsonStore:
    def __init__(self, path):
        self.path = path

    def load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                text = f.read()
        except FileNotFoundError:
            self.save([])
            return []
        except PermissionError:
            raise StorageError(f"Permission denied while reading {self.path}")
        if not text.strip():
            return []
        try:
            data = json.loads(text)
        except json.JSONDecodeError as e:
            raise StorageError(f"{self.path} is not valid JSON (line {e.lineno}, column {e.colno})")
        if not isinstance(data, list):
            raise StorageError(f"{self.path} should contain a JSON list")
        return data

    def save(self, records):
        folder = os.path.dirname(self.path) or "."
        tmp = None
        try:
            os.makedirs(folder, exist_ok=True)
            fd, tmp = tempfile.mkstemp(dir=folder, suffix=".tmp")
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(records, f, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.path)
        except PermissionError:
            raise StorageError(f"Permission denied while writing {self.path}")
        except OSError as e:
            raise StorageError(f"Could not write {self.path}: {e}")
        finally:
            if tmp and os.path.exists(tmp):
                os.remove(tmp)


class EventLog:
    def __init__(self, path):
        self.path = path

    def read_lines(self):
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                return [line.rstrip("\n") for line in f if line.strip()]
        except FileNotFoundError:
            return []
        except PermissionError:
            raise StorageError(f"Permission denied while reading {self.path}")

    def last_hash(self):
        lines = self.read_lines()
        return sha256_text(lines[-1]) if lines else GENESIS

    def append(self, event):
        line = json.dumps(event, sort_keys=True)
        folder = os.path.dirname(self.path) or "."
        try:
            os.makedirs(folder, exist_ok=True)
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(line + "\n")
                f.flush()
                os.fsync(f.fileno())
        except PermissionError:
            raise StorageError(f"Permission denied while writing {self.path}")
        except OSError as e:
            raise StorageError(f"Could not write {self.path}: {e}")

    def read_all(self):
        events, problems = [], []
        expected = GENESIS
        for number, line in enumerate(self.read_lines(), start=1):
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                problems.append(f"line {number}: not valid JSON")
                expected = sha256_text(line)
                continue
            if not isinstance(event, dict):
                problems.append(f"line {number}: not an event object")
            elif event.get("prev_hash") != expected:
                problems.append(f"line {number}: chain broken (earlier line edited, removed or reordered)")
                events.append(event)
            else:
                events.append(event)
            expected = sha256_text(line)
        return events, problems
