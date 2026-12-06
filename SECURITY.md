# Security and privacy policy

This repository contains no credentials, tokens, personal data or agent transcripts, and the harness never reads
them. If you find any, please open a private security advisory (GitHub: *Security → Report a vulnerability*) instead of a
public issue.

Executing third-party solutions: `harness.py evaluate` runs `run.sh` from the directory you give it. That is arbitrary code
execution. The harness uses a scrubbed environment and a fresh `HOME`, but it is **not a security sandbox**. Evaluate
untrusted submissions inside a container or VM without network access or credentials.
