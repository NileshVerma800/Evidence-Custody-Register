from evidence_register.errors import RegisterError
from evidence_register.report import save_report
from evidence_register.services import Register

register = Register("data")


def add_case():
    case_id = input("Case ID: ")
    submitted_by = input("Submitted by (person/department): ")
    description = input("Brief description: ")
    received = input("Received at (YYYY-MM-DD HH:MM, blank = now): ")
    case = register.register_case(case_id, submitted_by, description, received)
    print("Case registered:", case)


def add_evidence():
    evidence_id = input("Evidence ID: ")
    case_id = input("Case ID: ")
    path = input("Path to evidence file: ")
    item = register.register_evidence(evidence_id, case_id, path)
    print("Evidence registered:", item)


def transfer():
    evidence_id = input("Evidence ID: ")
    holder = register.current_holder(register.get_evidence(evidence_id).evidence_id)
    if holder:
        print("Current holder:", holder)
    giver = input("Giver: ")
    receiver = input("Receiver: ")
    purpose = input("Purpose: ")
    event = register.record_transfer(evidence_id, giver, receiver, purpose)
    print("Custody event recorded:", event)


def search_case():
    case, items = register.evidence_for_case(input("Case ID: "))
    print(case)
    if not items:
        print("  no evidence items yet")
    for item in items:
        print(" ", item)


def search_evidence():
    item = register.get_evidence(input("Evidence ID: "))
    print(item)
    events, _ = register.events_for(item.evidence_id)
    for event in events:
        print(" ", event)


def verify():
    evidence_id = input("Evidence ID: ")
    path = input("File to check (blank = registered path): ")
    ok, recorded, current = register.verify_evidence(evidence_id, path.strip() or None)
    print("Recorded:", recorded)
    print("Current: ", current)
    print("MATCH - content unchanged" if ok else "MISMATCH - file content has changed or it is a different file")


def report():
    text, path = save_report(register, input("Evidence ID: "))
    print(text)
    print("Saved to", path)


def check_log():
    problems = register.check_log()
    if not problems:
        print("Custody log OK, hash chain intact")
    for p in problems:
        print("Problem:", p)


MENU = {
    "1": ("Register case", add_case),
    "2": ("Register evidence item", add_evidence),
    "3": ("Record custody transfer", transfer),
    "4": ("Search by case ID", search_case),
    "5": ("Search by evidence ID", search_evidence),
    "6": ("Verify evidence hash", verify),
    "7": ("Custody report", report),
    "8": ("Check custody log", check_log),
}


def main():
    while True:
        print("\nEvidence Intake Register")
        for key, (label, _) in MENU.items():
            print(f"{key}. {label}")
        print("0. Exit")
        choice = input("Choose: ").strip()
        if choice == "0":
            break
        if choice not in MENU:
            print("Invalid choice")
            continue
        try:
            MENU[choice][1]()
        except RegisterError as e:
            print("Error:", e)


if __name__ == "__main__":
    main()
