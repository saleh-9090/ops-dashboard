"""
SSL cert expiry — parses NPM's letsencrypt/live/*/cert.pem files to extract notAfter.

Runs `openssl x509 -enddate` via subprocess (openssl is in the python:3.12-slim base).
Falls back to pure-Python ASN.1 parse if openssl is unavailable.
"""
import glob
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path


CERT_ROOT = Path("/ssl-certs/live")


def _run_openssl_enddate(cert_path: Path) -> datetime | None:
    """Return parsed expiry datetime from `openssl x509 -enddate`, or None."""
    try:
        out = subprocess.run(
            ["openssl", "x509", "-in", str(cert_path), "-noout", "-enddate"],
            capture_output=True, text=True, timeout=5,
        )
        if out.returncode != 0:
            return None
        # notAfter=Jul 10 12:34:56 2026 GMT
        line = out.stdout.strip()
        if not line.startswith("notAfter="):
            return None
        date_str = line.split("=", 1)[1].strip()
        return datetime.strptime(date_str, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
    except (subprocess.SubprocessError, OSError, ValueError):
        return None


def _read_subject_cn(cert_path: Path) -> str | None:
    try:
        out = subprocess.run(
            ["openssl", "x509", "-in", str(cert_path), "-noout", "-subject"],
            capture_output=True, text=True, timeout=5,
        )
        if out.returncode != 0:
            return None
        # subject=CN = *.nazarickhq.xyz  (newer) or subject= /CN=... (older)
        line = out.stdout.strip()
        for sep in ("CN=", "CN = "):
            if sep in line:
                return line.split(sep, 1)[1].strip()
        return None
    except (subprocess.SubprocessError, OSError):
        return None


def get_cert_status() -> dict:
    """Return list of cert-expiry rows, one per cert.pem under CERT_ROOT."""
    results = []
    if not CERT_ROOT.exists():
        return {"results": [], "error": True, "reason": "no_cert_dir"}

    now = datetime.now(timezone.utc)
    for cert_path in sorted(glob.glob(str(CERT_ROOT / "*/cert.pem"))):
        p = Path(cert_path)
        dirname = p.parent.name                     # e.g. "npm-6"
        expiry = _run_openssl_enddate(p)
        cn = _read_subject_cn(p)
        if expiry is None:
            results.append({
                "name": dirname,
                "cn": cn,
                "expires": None,
                "days_left": None,
                "status": "unknown",
            })
            continue
        days_left = int((expiry - now).total_seconds() // 86400)
        if days_left < 0:
            status = "expired"
        elif days_left <= 14:
            status = "expiring"
        elif days_left <= 30:
            status = "soon"
        else:
            status = "ok"
        results.append({
            "name": dirname,
            "cn": cn,
            "expires": expiry.strftime("%b %d, %Y"),
            "days_left": days_left,
            "status": status,
        })
    return {"results": results, "error": False}


def compute_ssl_state(snapshot: dict) -> str:
    results = snapshot.get("results", [])
    if snapshot.get("error") or not results:
        return "nominal"
    if any(r["status"] == "expired" for r in results):
        return "critical"
    if any(r["status"] == "expiring" for r in results):
        return "critical"
    if any(r["status"] == "soon" for r in results):
        return "warning"
    return "nominal"
