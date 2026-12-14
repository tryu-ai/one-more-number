"""Offline tests for exports, comparisons and the 127.0.0.1 adapter."""

import io
import json
import sys
from contextlib import redirect_stderr
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "bench"
sys.path.insert(0, str(HERE))
from portable import bank, compare, dump, read_answers, score, records  # noqa: E402
from loopback import run, send  # noqa: E402


def invalid(fn, *args):
    try:
        fn(*args)
    except (ValueError, FileExistsError):
        return
    raise AssertionError("Unexpected acceptance")


def check(tmp):
    tasks = bank()
    assert len(set(t["prompt"] for t in tasks.values())) == 144
    for kind in ["requests", "example"]:
        dst = HERE / (kind + ".jsonl")
        assert dst.read_bytes() == dump(kind).encode("utf8")
    assert all(set(t) == {"id", "prompt"} for t in records("requests"))
    demo = score(read_answers(HERE / "example.jsonl"))
    independent = json.loads((HERE / "results/recount.json").read_text())["natural"][
        "quick"
    ]
    for name, value in independent.items():
        if name != "generated":
            assert demo["total"][name] == value
    perfect = {k: t["right"] for k, t in tasks.items()}
    yes = score(perfect)
    assert yes["total"]["all"] == 24 and yes["total"]["correct"] == 144
    change = compare(demo, yes)
    assert len(change["joint"]["gained"]) == 23 and change["joint"]["lost"] == []
    always = score({k: "A" for k in tasks})
    assert always["total"]["stuck"] == 24 and always["total"]["paired"] == 0
    assert always["total"]["correct"] == 48
    sample = (HERE / "example.jsonl").read_text().splitlines()[0]
    dst = tmp / "adversarial.jsonl"
    for content in [
        "",
        sample + "\n" + sample,
        '{"id":1,"answer":"A"}',
        sample[:-1] + ',"answer":"B"}',
        "[]",
        sample[:-3] + 'x"}',
        "x" * 131073,
    ]:
        dst.write_text(content)
        invalid(read_answers, dst)
    dst.write_text("\ufeff" + sample + "\r\n", encoding="utf8")
    assert score(read_answers(dst))["total"]["missing"] == 143
    reversed_answers = {
        k: next(
            v["right"]
            for v in tasks.values()
            if v["case"] == t["case"]
            and v["lang"] == t["lang"]
            and v["stage"] != t["stage"]
            and v["stage"] in ("pass", "fail")
        )
        for k, t in tasks.items()
        if t["stage"] in ("pass", "fail")
    }
    assert score(reversed_answers)["total"]["reverse"] == 24


def mock(tmp):
    expected = {t["prompt"]: t["right"] for t in bank().values()}
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            return

        def do_POST(self):
            assert self.path == "/v1/chat/completions"
            data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            assert (
                data["temperature"] == 0
                and not data["stream"]
                and data["max_tokens"] == 47
            )
            (msg,) = data["messages"]
            assert msg["role"] == "user"
            q = msg["content"]
            if q == "redirect":
                self.send_response(302)
                self.send_header("Location", "/elsewhere")
                self.end_headers()
                return
            r = "stop"
            if q in expected:
                seen.append(q)
                out = expected[q]
            else:
                r = "length" if q == "limit" else "stop"
                out = "A" if q == "limit" else "The answer is A"
            payload = json.dumps(
                {
                    "choices": [
                        dict(
                            message=dict(content=out, reasoning_content="fixture"),
                            finish_reason=r,
                        )
                    ]
                }
            ).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        port = server.server_address[1]
        t = Thread(target=server.serve_forever, daemon=True)
        t.start()
        try:
            invalid(send, port, "redirect", "mock", 47, 10)
            assert send(port, "limit", "mock", 47, 10) == "limit"
            assert send(port, "extra", "mock", 47, 10) == "format"
            dst = tmp / "mock.jsonl"
            with redirect_stderr(io.StringIO()):
                total = run(dst, port, "mock", 47, 10)
                invalid(run, dst, port, "mock", 47, 10)
                invalid(run, dst, port, "name:cloud", 47, 10)
            assert (
                len(seen) == len(set(seen)) == total["correct"] == 144
                and total["all"] == 24
            )
            assert "fixture" not in dst.read_text()
            assert total == score(read_answers(dst))["total"]
        finally:
            server.shutdown()
            t.join()


if __name__ == "__main__":
    with TemporaryDirectory() as d:
        check(Path(d))
        mock(Path(d))
    print(
        "144 independent mock requests, malformed inputs, abstention, reversals, and example replay passed."
    )
