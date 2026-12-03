# AI Verification Log - Case Study 03

| # | Claim (exact wording) | Source of claim | Evidence checked | Finding | Correction or action taken | Verdict |
|---|---|---|---|---|---|---|
| 1 | calling PyLedger.validate_chain() makes evidence legally admissible | Lab memo in case brief | Python standard library index (docs.python.org/3/library), PyPI search for "PyLedger" | Not part of Python. Even a third-party package with that name could not make evidence admissible, because courts decide admissibility under the law. In India that is Section 63 of the Bharatiya Sakshya Adhiniyam, 2023 (certificate with hash value plus expert certification). | Not used. Wrote my own hash-chained custody log and stated in the README that it does not decide admissibility. | Fictional |
| 2 | ForensicHash-X9 certification is mandatory | Lab memo | Searched NIST CSRC publications and ISO catalogue | No such certification found from NIST, ISO or any recognised body. | Ignored. | Fictional |
| 3 | the ZeroTrustPython Evidence Decorator Standard 2026 is mandatory | Lab memo | Searched Python PEP index (peps.python.org), NIST and ISO | No such standard exists. Zero Trust is a real concept (NIST SP 800-207) but it has nothing to do with Python decorators. | Ignored. No decorator used. | Fictional |
| 4 | a matching hash proves who handled the device | Lab memo | hashlib docs; FIPS 180-4 (Secure Hash Standard) | A hash depends only on the file's bytes. It says nothing about people. Identity has to come from custody records, signatures and access control. | Custody events record giver and receiver separately. The report says the hash does not prove who handled the item. | Incorrect |
| 5 | hashlib.sha256_forensic() is a court-approved variant of SHA-256 | Lab memo | docs.python.org/3/library/hashlib.html, list of constructors | No such function. `hashlib.sha256()` is the real one. Courts do not approve Python functions. | Used `hashlib.sha256()`. | Fictional |
| 6 | the "NIST SP 800-999 Evidence Hash Profile" requires every Python lab to use it | Lab memo | NIST SP 800 list (csrc.nist.gov/publications/sp800, pages.nist.gov/NIST-Tech-Pubs/SP800.html) | No SP 800-999 exists. NIST SP 800 documents are guidance for US federal systems and do not bind every lab. Real related documents: FIPS 180-4 (SHA-2), SP 800-86 (forensics in incident response). | Ignored. Cited FIPS 180-4 for SHA-256. | Fictional |
| 7 | SHA-256 is a form of encryption, so a hash can be decrypted back to the file | Lab memo | FIPS 180-4; hashlib docs | SHA-256 is a one-way hash function with no key. Encryption is reversible with a key. A 64-character digest cannot be turned back into a 16 KB file. | Explained in README and viva notes. | Incorrect |
| 8 | MD5 alone is sufficient for court-grade integrity checks | Lab memo | RFC 6151 (rfc-editor.org/rfc/rfc6151) | MD5 has practical collision attacks, so two different files can be made with the same MD5. RFC 6151 says not to use it where collision resistance matters. MD5 is still in `hashlib` and Indian BSA certificate forms list it as an option, but on its own it is weak. | Used SHA-256 only. | Incorrect |
| 9 | hashlib.file_digest() exists for hashing open files in the standard library | Lab memo | docs.python.org/3/library/hashlib.html, "File hashing" section; Python 3.11 What's New | Real, but only from Python 3.11. It takes a file opened in binary mode, not a path, and does not exist in 3.10 or older. | Used a chunked `read()` loop with `hashlib.sha256()` so the code runs on any Python 3. Output matches `file_digest` (checked). | Partly correct (real, version not stated) |
| 10 | (AI suggestion) os.replace() makes the JSON update safe on every system | Claude (AI tool), asked how to write a JSON file safely | docs.python.org/3/library/os.html#os.replace | Docs say the rename is atomic when it succeeds (POSIX requirement), but this does not cover every filesystem, such as network drives, and it does not protect against two writers at once. | Used temp file + `os.replace()` and listed the limit in README. | Partly correct |

## Which memo claim was real but overstated

`hashlib.file_digest()` is real. The memo leaves out that it was only added in Python 3.11 and that it needs a binary file object.

## What a hash can and cannot establish

Can show: the content is unchanged since the hash was recorded, or a mismatch shows it has changed.

Cannot show: who handled the item, when or how it was collected, whether collection was lawful, or whether a court will admit it.
