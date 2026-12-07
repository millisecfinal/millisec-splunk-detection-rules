# MilliSec — Splunk Detection Rules (Detection-as-Code)

Version-controlled **Splunk detection rules** for the MilliSec Blue Team SOC.

Instead of writing detection logic by clicking inside the Splunk UI, every rule
lives here in Git as a structured file. A Python deployer reads these files and
pushes them into Splunk through the **Splunk REST API**. GitHub is the single
source of truth: change a rule here, run the deployer, and Splunk is updated.

This is the professional **Detection-as-Code** workflow used by modern SOC teams —
it gives version history, peer review, rollback, and repeatable deployment.

```
   ┌──────────────┐   git pull    ┌──────────────┐   REST API     ┌────────────┐
   │   GitHub     │ ────────────▶ │  deploy_     │ ─────────────▶ │  Splunk    │
   │  (rules/*.yml)│               │  rules.py    │  /saved/searches│  (alerts)  │
   └──────────────┘               └──────────────┘                └────────────┘
      source of truth                 sync engine                   enforcement
```

## Repository structure

```
.
├── rules/            # one YAML file per detection rule (the source of truth)
├── sync/
│   ├── deploy_rules.py   # reads rules/ and pushes them to Splunk via REST API
│   └── config.example.ini
├── requirements.txt
└── README.md
```

Each rule file is SIGMA-inspired and self-contained: metadata (OWASP + MITRE
ATT&CK mapping, severity), the schedule, and the full SPL detection search.

## Rule catalogue (15 rules)

| # | Rule | OWASP / Category | MITRE | Severity |
|---|------|------------------|-------|----------|
| 1 | A01 Path Traversal / LFI | A01 Broken Access Control | T1083 | High |
| 2 | A01 Directory Enumeration | A01 Broken Access Control | T1595.003 | Medium |
| 3 | A02 Sensitive Data Exposure | A02 Cryptographic Failures | T1552.001 | High |
| 4 | A03 SQL Injection | A03 Injection | T1190 | Critical |
| 5 | A03 XSS | A03 Injection | T1059.007 | High |
| 6 | A03 Command Injection | A03 Injection | T1059 | Critical |
| 7 | A05 Sensitive File Access | A05 Security Misconfiguration | T1595.002 | Medium |
| 8 | A06 Exploit Probe | A06 Vulnerable Components | T1190 | Critical |
| 9 | A07 Web Login Brute Force | A07 Auth Failures | T1110 | High |
| 10 | A10 SSRF | A10 Server-Side Request Forgery | T1190 | High |
| 11 | Scanner / Hacking Tool | Reconnaissance | T1595 | Medium |
| 12 | Mail Brute Force | A07 Auth Failures | T1110.001 | High |
| 13 | Mail Impossible Travel | Anomalous Authentication | T1078 | High |
| 14 | Mail Blocked Attachment | A08 Integrity Failures | T1566.001 | Medium |
| 15 | Log Source Silent (health) | A09 Logging & Monitoring | T1562.008 | High |

Rules 1–11 run against the web index (Nginx reverse-proxy logs), 12–14 against
the mail index (iRedMail logs — fulfilling the Blue-Team mail monitoring
requirements: brute force, impossible travel, blocked attachments), and 15 is a
detection-health rule that fires if any log source goes silent.

## Deploying the rules to Splunk

Run on the Splunk server (it reaches the Splunk REST API on `localhost:8089`).

```bash
# 1. get the rules
git clone https://github.com/millisecfinal/millisec-splunk-detection-rules.git
cd millisec-splunk-detection-rules

# 2. install dependencies
pip install -r requirements.txt --break-system-packages

# 3. provide the Splunk admin password via an environment variable
export SPLUNK_PASS='your-splunk-admin-password'

# 4. deploy every rule through the REST API
cd sync
python3 deploy_rules.py
```

Optional environment variables: `SPLUNK_URL` (default `https://localhost:8089`),
`SPLUNK_USER` (default `admin`), `SPLUNK_APP` (default `millisec_soc`).

Each rule is created or updated as a scheduled alert that runs every 5 minutes
and sends a Telegram notification when an attack is detected.

## Updating a rule (the point of Detection-as-Code)

1. Edit the rule file in GitHub (web editor or a commit).
2. On the Splunk server: `git pull`
3. Re-run: `python3 sync/deploy_rules.py`

The REST API updates the existing rule in place — no manual editing inside
Splunk. Full change history stays in Git.

## Security notes

- No secrets are stored in this repository. The Splunk password is supplied at
  run time through an environment variable; the Telegram bot token lives only on
  the Splunk server (in the `millisec_soc` app configuration).
- `config.ini`, `.env` and credential files are git-ignored.

---

**MilliSec Blue Team** · Cybersecurity final project · Detection-as-Code
