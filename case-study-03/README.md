# Digital Evidence Intake and Chain-of-Custody Register

Case Study 03 - Python Programming (MCA)
Nilesh Verma, Roll No. 58

## Problem

A small digital-forensics lab needs a register for incoming cases and evidence files. Each evidence item is linked to a case and gets a SHA-256 hash at intake, and every handover is recorded as a custody event. This is an administrative prototype only. It does not acquire evidence and does not replace validated lab procedures.

## Features

- Register cases (case ID, received date/time, submitted by, description)
- Register evidence items (evidence ID, original filename, size, SHA-256 computed with `hashlib`)
- Record custody transfers (giver, receiver, timestamp, purpose)
- Search by case ID or evidence ID
- Re-check a file's hash to detect changes
- Custody report for one evidence item, saved to `reports/`
- Custody events are append-only, and each event stores the hash of the previous line, so editing or deleting an earlier event is detected
- The giver of a transfer must be the current holder
- Clear messages for missing files, permission errors, duplicate IDs, unknown IDs, invalid dates and malformed JSON

## Project structure

```
case-study-03/
├── main.py
├── evidence_register/
│   ├── errors.py
│   ├── models.py
│   ├── hashing.py
│   ├── storage.py
│   ├── services.py
│   └── report.py
├── data/
│   ├── cases.json
│   ├── evidence.json
│   └── custody_events.jsonl
├── sample_evidence/
├── reports/
├── sample_output/
├── tests/
│   └── test_application.py
├── AI_Verification_Log.md
└── README.md
```

## Setup and run

Needs Python 3.8 or newer. No external packages are used, so there is no `requirements.txt`.

Open PowerShell in the folder that contains `case-study-03`, then:

```powershell
cd case-study-03
python main.py
```

Run the tests:

```powershell
cd case-study-03
python -m unittest discover -s tests -v
```

## Storage

| File | Content |
|---|---|
| `data/cases.json` | list of cases |
| `data/evidence.json` | list of evidence items with recorded hash |
| `data/custody_events.jsonl` | one custody event per line, only ever appended to |

JSON files are written to a temporary file first and then swapped in with `os.replace()`, so a failed write leaves the old file intact. If a JSON file is missing it is created as `[]`. An empty file is treated as no records, and a malformed one gives an error message instead of a crash.

## Tests

13 unittest cases in `tests/test_application.py`, covering hash correctness, duplicate IDs, invalid input, unknown IDs, missing file, permission error, changed file, append-only events, wrong giver, edited log, missing/empty/malformed JSON, failed write and the custody report. Output is in `sample_output/test_results.txt`. A full menu run is in `sample_output/terminal_run.txt`.

## What a hash can and cannot show

A matching SHA-256 shows that the file content is the same as when it was registered. A mismatch shows that the content changed or that it is a different file. A hash does not show who handled the item, when it was collected, whether it was collected lawfully, or whether it is admissible in court.

In a real lab, timestamps from a trusted clock, access control, backups and validated procedures matter because the register itself can be edited by anyone with file access. In India, Section 63 of the Bharatiya Sakshya Adhiniyam, 2023 requires a certificate with the hash value and an expert's certification for electronic records. Admissibility is decided by the court, not by software.

## Known limitations

- No user login, so anyone with access to the folder can add events under any name
- The hash chain detects edits to the custody log but cannot stop someone from rewriting the whole log and recomputing every hash
- Timestamps come from the local computer clock
- Not safe for several users writing at the same time
- Evidence files are referenced by path and are not copied into secure storage
- `os.replace()` is atomic on normal local filesystems, but that guarantee may not hold on network drives or some other filesystems
