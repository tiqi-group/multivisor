"""Optional Circus service links for monitored processes."""

import json
import logging
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen

from gevent import joinall, killall, spawn

log = logging.getLogger("multivisor.circus")

REQUEST_TIMEOUT = 0.75
SUPERVISOR_TIMEOUT = 2.0
LOOKUP_WORKERS = 4


def _read_json(request, uid):
    try:
        with urlopen(request, timeout=REQUEST_TIMEOUT) as response:
            data = json.load(response)
    except HTTPError as error:
        error.close()
        log.debug("Circus lookup for %s returned HTTP %s", uid, error.code)
        return {}
    except (HTTPException, OSError, ValueError) as error:
        log.debug("Circus lookup for %s failed: %s", uid, error)
        return {}
    return data if isinstance(data, dict) else {}


def _get_link(process, base_url):
    request = Request(
        f"{base_url}/services/supervisor",
        data=json.dumps({"host": process["host"], "process": process["name"]}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    mapping = _read_json(request, process["uid"])
    url = mapping.get("url")
    service_id = mapping.get("id")
    if not isinstance(url, str) or not isinstance(service_id, (int, str)):
        return
    if str(service_id) in ("", ".", ".."):
        return
    try:
        parsed = urlsplit(url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            return
    except ValueError:
        return

    # Keep the registered link available if the description lookup fails.
    process.update(circus_id=service_id, gui_url=url)
    details_url = f"{base_url}/services/{quote(str(service_id), safe='')}"
    details = _read_json(Request(details_url), process["uid"])
    if isinstance(details.get("name"), str):
        process["gui_name"] = details["name"]
    if isinstance(details.get("description"), str):
        process["gui_desc"] = details["description"]


def enrich_processes(processes, base_url):
    """Look up a supervisor's links within one shared time budget."""
    base_url = base_url.rstrip("/")
    try:
        parsed = urlsplit(base_url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.query or parsed.fragment:
            raise ValueError("expected an HTTP(S) base URL")
    except ValueError as error:
        log.warning("Invalid MULTIVISOR_CIRCUS_URL: %s", error)
        return

    pending = iter(processes)

    def lookup():
        for process in pending:
            _get_link(process, base_url)

    workers = [spawn(lookup) for _ in range(min(len(processes), LOOKUP_WORKERS))]
    try:
        joinall(workers, timeout=SUPERVISOR_TIMEOUT)
    finally:
        unfinished = [worker for worker in workers if not worker.ready()]
        if unfinished:
            killall(unfinished)
            log.debug("Circus lookup time budget reached")
