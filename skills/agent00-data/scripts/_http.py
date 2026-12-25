"""Polite HTTP for Agent00 fetchers: on-disk cache, retries with backoff, a minimum gap between calls."""
import hashlib
import os
import shutil
import subprocess
import time
import urllib.error
import urllib.request

CACHE_DIR = os.environ.get("AGENT00_CACHE", os.path.join(os.path.expanduser("~"), ".cache", "agent00"))
MIN_GAP = float(os.environ.get("AGENT00_MIN_GAP", "0.4"))
_last = [0.0]


def get(url, headers=None, max_age=3600, retries=4, timeout=30):
    """Return the body of url as bytes. A cached copy younger than max_age seconds is reused."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    path = os.path.join(CACHE_DIR, hashlib.sha1(url.encode()).hexdigest())
    if max_age and os.path.exists(path) and time.time() - os.path.getmtime(path) < max_age:
        with open(path, "rb") as f:
            return f.read()
    hdrs = {"User-Agent": "a00-fetch/0.1 (python-urllib)", "Accept": "*/*"}
    hdrs.update(headers or {})
    err = None
    for attempt in range(retries):
        wait = MIN_GAP - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            req = urllib.request.Request(url, headers=hdrs)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
            with open(path, "wb") as f:
                f.write(body)
            return body
        except urllib.error.HTTPError as e:
            err = e
            if e.code in (400, 401, 403, 404):
                break  # asking again will not change the answer
        except (urllib.error.URLError, OSError) as e:
            err = e
        time.sleep(2 ** attempt)
    # Some hosts stall Python's client but answer curl; try it once before giving up.
    if shutil.which("curl") and not isinstance(err, urllib.error.HTTPError):
        cmd = ["curl", "-sS", "-f", "-L", "-m", "60"]
        for k, v in hdrs.items():
            cmd += ["-H", "%s: %s" % (k, v)]
        done = subprocess.run(cmd + [url], capture_output=True)
        if done.returncode == 0 and done.stdout:
            with open(path, "wb") as f:
                f.write(done.stdout)
            return done.stdout
    raise SystemExit("fetch failed: %s (%s)" % (url, err))
