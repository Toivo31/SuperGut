"""Exercise real HTTP transport against a local server; no paid model calls."""
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import pickle
import threading

import pytest

from sim.config import DEFAULT_CONFIG
from sim.llm import LLMClient, SystemPrompt


@pytest.fixture
def endpoint():
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):
            pass

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            with self.server.guard:
                self.server.received.append((self.client_address, body))
                text = self.server.replies.pop(0) if self.server.replies else '{"ok": true}'
            if self.server.barrier:
                self.server.barrier.wait(timeout=5)
            payload = json.dumps({"choices": [{"message": {"content": text}}], "usage": {
                "cost": 0.001, "prompt_tokens": 1000, "completion_tokens": 10,
                "prompt_tokens_details": {"cached_tokens": 600, "cache_write_tokens": 200}}}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    server.received, server.replies, server.barrier = [], [], None
    server.guard = threading.Lock()
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    cfg = dict(DEFAULT_CONFIG["llm"], base_url=f"http://127.0.0.1:{server.server_port}/",
               model="anthropic/test", role_models={}, api_key="fake", retries=1)
    client = LLMClient(cfg)
    try:
        yield client, server
    finally:
        while not client._http_pool.empty():
            client._http_pool.get_nowait().close()
        server.shutdown()
        server.server_close()
        thread.join()


def messages(user="monthly state"):
    return [{"role": "system", "content": "Stable instructions"}, {"role": "user", "content": user}]


def test_reuses_connection_and_caches_only_system_prefix(endpoint):
    client, server = endpoint
    original = messages()
    client._post(original)
    client._post(messages("changed state"))
    first, second = server.received
    assert first[0] == second[0]  # Same TCP connection, despite separate requests.
    assert first[1]["session_id"] == second[1]["session_id"]
    assert first[1]["messages"][0]["content"][0]["cache_control"] == {"type": "ephemeral"}
    assert second[1]["messages"][1] == messages("changed state")[1]
    assert original == messages()  # Transport must not modify the retry's input.
    client._post([dict(original[0], content="New instructions"), original[1]])
    assert server.received[-1][1]["session_id"] != first[1]["session_id"]


@pytest.mark.parametrize("model,enabled", [("openai/test", True), ("anthropic/test", False)])
def test_other_models_and_cache_opt_out(endpoint, model, enabled):
    client, server = endpoint
    client.cfg["prompt_cache"] = enabled
    client._post(messages(), model)
    body = server.received[0][1]
    assert body["messages"] == messages()
    assert ("session_id" in body) == enabled


def test_retry_keeps_one_copy_of_context_and_accumulates_usage(endpoint, monkeypatch):
    client, server = endpoint
    server.replies = ["not json", '{"ok": true}']
    monkeypatch.setattr("sim.llm.time.sleep", lambda seconds: None)
    result, meta = client.call_json("dm_narrator", "Instructions", "Long original context", lambda d: d, {})
    assert result == {"ok": True} and meta["attempts"] == 2
    retry = server.received[1][1]["messages"]
    assert retry[1]["content"] == "Long original context"
    assert "Long original context" not in retry[2]["content"]
    assert meta["cached_tokens"] == 1200 and meta["cache_write_tokens"] == 400
    assert meta["prompt_tokens"] == 2000 and meta["cost_usd"] == pytest.approx(0.002)
    assert meta["elapsed_s"] >= 0


def test_parallel_calls_lease_separate_sessions_and_resume_recreates_pool(endpoint):
    client, server = endpoint
    server.barrier = threading.Barrier(3)
    with ThreadPoolExecutor(3) as executor:
        results = list(executor.map(lambda _: client._post(messages()), range(3)))
    assert len(results) == 3 and len({address for address, _ in server.received}) == 3
    assert client._http_pool.qsize() == 3
    restored = pickle.loads(pickle.dumps(client))
    assert restored._http_pool.empty()
    assert restored.cfg == client.cfg
    server.barrier = None
    restored._post(messages())
    restored._http_pool.get_nowait().close()


def test_fallback_records_total_usage_and_timing(endpoint, monkeypatch):
    client, server = endpoint
    server.replies = ["invalid", "invalid"]
    monkeypatch.setattr("sim.llm.time.sleep", lambda seconds: None)
    result, meta = client.call_json("generator", "Instructions", "Context", lambda d: d, {"fallback": True})
    assert result == {"fallback": True} and meta["fallback"]
    assert meta["cached_tokens"] == 1200 and meta["elapsed_s"] >= 0


def test_live_firm_details_stay_after_shared_cache_boundary(endpoint):
    client, server = endpoint
    for firm in ("F1", "F2"):
        system = SystemPrompt("Shared rules", f"\nFirm {firm}, headroom 100")
        restored = pickle.loads(pickle.dumps(system))
        assert restored.cache_prefix_length == len("Shared rules")
        client._post([{"role": "system", "content": restored}, messages()[1]])
    first, second = [body for _, body in server.received]
    assert first["session_id"] == second["session_id"]
    for body, firm in zip((first, second), ("F1", "F2")):
        prefix, live = body["messages"][0]["content"]
        assert prefix["text"] == "Shared rules" and "cache_control" in prefix
        assert live == {"type": "text", "text": f"\nFirm {firm}, headroom 100"}
