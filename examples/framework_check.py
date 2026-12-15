"""Optional local integration check. See README for the four test dependencies."""
import asyncio
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx
from fastapi import FastAPI
from flask import Flask
from prometheus_client.parser import text_string_to_metric_families

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/defense-ledger/scripts"))
from guard import ASGIGuard, Guard
sys.path.pop(0)


async def asgi_codes(transport):
    async with httpx.AsyncClient(transport=transport, base_url="http://example.invalid") as client:
        return [(await client.get(path)).status_code for path in ("/lab-token", "/health", "/health")]


def check():
    peer = "192.0.2.42"
    calls = []
    flask = Flask(__name__)
    api = FastAPI()

    @flask.get("/health")
    def wsgi_health():
        calls.append("flask")
        return "ok"

    @api.get("/health")
    async def asgi_health():
        calls.append("fastapi")
        return {"ok": True}

    with TemporaryDirectory() as folder:
        policy = dict(limit=2, window=60, max_inflight=4, decoy_paths=["/lab-token"], key=os.urandom(32),
                      database=Path(folder).resolve() / "demo.sqlite")
        flask.wsgi_app = Guard(flask.wsgi_app, **policy)
        protected = ASGIGuard(api, **policy)
        with flask.test_client() as client:
            response = client.get("/health", environ_overrides={"REMOTE_ADDR": peer})
            codes = [response.status_code]
            response.close()
        transport = httpx.ASGITransport(app=protected, client=(peer, 443))
        codes.extend(asyncio.run(asgi_codes(transport)))
        samples = [sample for metric in text_string_to_metric_families(protected.metrics())
                   for sample in metric.samples if sample.labels == {"outcome": "limited"}]
        if codes != [200, 404, 200, 429] or calls != ["flask", "fastapi"]:
            raise RuntimeError(f"Unexpected admission sequence {codes}, {calls}")
        event = protected.pop_decoy_event()
        if not event or not event["blocked"] or event["count"] != 1:
            raise RuntimeError("Missing enforced decoy event")
        if len(samples) != 1 or samples[0].value != 1 or flask.wsgi_app.snapshot()["inflight"]:
            raise RuntimeError("Metrics or streaming lifecycle mismatch")
        print("Flask 200 -> decoy 404 -> FastAPI 200 -> FastAPI 429 | app calls=2 | limited=1")


if __name__ == "__main__":
    check()
