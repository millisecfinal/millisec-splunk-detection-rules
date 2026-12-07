#!/usr/bin/env python3
"""
MilliSec Blue Team - Detection-as-Code deployer.

Reads the YAML detection rules in ../rules/ and creates or updates them as
scheduled alerts in Splunk through the Splunk REST API (saved searches).

GitHub is the single source of truth: edit a rule in GitHub, `git pull` on the
Splunk server, run this script, and the change is pushed into Splunk via the API.

Configuration comes from environment variables (never hard-code secrets):
    SPLUNK_URL   Splunk management endpoint   (default https://localhost:8089)
    SPLUNK_USER  Splunk admin user            (default admin)
    SPLUNK_PASS  Splunk admin password        (required)
    SPLUNK_APP   Target app context           (default millisec_soc)

Usage:
    pip install -r ../requirements.txt
    export SPLUNK_PASS='your-splunk-admin-password'
    python3 deploy_rules.py
"""
import os
import sys
import glob
import urllib3
import requests
import yaml

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

SPLUNK_URL = os.environ.get("SPLUNK_URL", "https://localhost:8089").rstrip("/")
USER = os.environ.get("SPLUNK_USER", "admin")
PASS = os.environ.get("SPLUNK_PASS")
APP = os.environ.get("SPLUNK_APP", "millisec_soc")
RULES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "rules")

if not PASS:
    sys.exit("ERROR: environment variable SPLUNK_PASS is not set.")


def ss_url(name=None):
    base = f"{SPLUNK_URL}/servicesNS/nobody/{APP}/saved/searches"
    if name:
        return f"{base}/{requests.utils.quote(name, safe='')}"
    return base


def exists(name):
    r = requests.get(ss_url(name), auth=(USER, PASS),
                     params={"output_mode": "json"}, verify=False, timeout=30)
    return r.status_code == 200


def build_params(rule):
    return {
        "search": rule["search"].strip(),
        "description": rule.get("description", ""),
        "is_scheduled": "1",
        "cron_schedule": rule.get("schedule", "*/5 * * * *"),
        "dispatch.earliest_time": rule.get("earliest", "-5m@m"),
        "dispatch.latest_time": rule.get("latest", "now"),
        "alert_type": "number of events",
        "alert_comparator": "greater than",
        "alert_threshold": str(rule.get("threshold", 0)),
        "alert.track": "1",
        "alert.severity": str(rule.get("severity_num", 4)),
        "alert.digest_mode": "1",
        "alert.suppress": "1",
        "alert.suppress.period": f"{rule.get('throttle_seconds', 3600)}s",
        "actions": rule.get("action", "telegram_alert"),
        "disabled": "0" if rule.get("status", "enabled") == "enabled" else "1",
    }


def deploy(rule):
    name = rule["name"]
    params = build_params(rule)
    if exists(name):
        r = requests.post(ss_url(name), auth=(USER, PASS), data=params,
                          verify=False, timeout=30)
        action = "UPDATED"
    else:
        params["name"] = name
        r = requests.post(ss_url(), auth=(USER, PASS), data=params,
                          verify=False, timeout=30)
        action = "CREATED"
    ok = r.status_code in (200, 201)
    tag = "OK  " if ok else f"FAIL({r.status_code})"
    print(f"[{tag}] {action:7} {name}")
    if not ok:
        print("        ", r.text[:300].replace("\n", " "))
    return ok


def main():
    files = sorted(glob.glob(os.path.join(RULES_DIR, "*.yml")) +
                   glob.glob(os.path.join(RULES_DIR, "*.yaml")))
    if not files:
        sys.exit("No rule files found in rules/")
    print(f"MilliSec Detection-as-Code -> {SPLUNK_URL}  (app={APP})")
    print(f"Deploying {len(files)} rules\n")
    ok = 0
    for f in files:
        with open(f) as fh:
            rule = yaml.safe_load(fh)
        if not rule or "name" not in rule or "search" not in rule:
            print(f"[SKIP] {os.path.basename(f)} - missing name/search")
            continue
        if deploy(rule):
            ok += 1
    print(f"\nDone: {ok}/{len(files)} rules deployed to Splunk.")
    sys.exit(0 if ok == len(files) else 1)


if __name__ == "__main__":
    main()
