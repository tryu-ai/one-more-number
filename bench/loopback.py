"""Optional client for an existing, trusted chat server on 127.0.0.1. No dependencies."""

import argparse
import http.client
import json
from pathlib import Path
import re
import sys
from portable import LETTERS, records, score, read_answers


def send(port, prompt, model, cap, timeout):
    req = dict(
        model=model,
        stream=False,
        max_tokens=cap,
        temperature=0,
        messages=[dict(role="user", content=prompt)],
    )
    con = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        con.request(
            "POST",
            "/v1/chat/completions",
            json.dumps(req).encode("utf8"),
            headers={"Content-Type": "application/json"},
        )
        r = con.getresponse()
        if r.status != 200:
            raise ValueError(f"HTTP {r.status}. Check your server and model.")
        buf = r.read(2**21 + 1)
        if len(buf) > 2**21:
            raise ValueError("Reply over 2 MiB")
    finally:
        con.close()
    try:
        choice = json.loads(buf)["choices"][0]
        finish = choice["finish_reason"]
        answer = choice["message"].get("content")
    except (
        ValueError,
        KeyError,
        AttributeError,
        IndexError,
        TypeError,
        RecursionError,
    ):
        raise ValueError("Expected a chat completion with a finish reason") from None
    if finish == "length":
        return "limit"
    if finish != "stop":
        return "error"
    if not isinstance(answer, str) or answer.strip() not in LETTERS:
        return "format"
    return answer.strip()


def run(dest, port, model, cap, timeout):
    if (
        not re.fullmatch(r"[a-zA-Z0-9_.:/+-]{1,160}", model)
        or "cloud" in model.lower()
        or "://" in model
    ):
        raise ValueError("Choose an already installed model by its local name")
    if not 1 <= port <= 65535 or not 1 <= cap <= 65536 or not 1 <= timeout <= 3600:
        raise ValueError("Check the port, token limit and timeout")
    with dest.open("x", encoding="utf8", newline="\n") as stream:
        for n, t in enumerate(records("requests"), 1):
            # One single-turn request. Never save free text, tool calls or reasoning.
            state = send(port, t["prompt"], model, cap, timeout)
            stream.write(
                json.dumps(dict(id=t["id"], answer=state), separators=(",", ":")) + "\n"
            )
            stream.flush()
            if n == 1 or n % 12 == 0:
                print(f"{n}/144", file=sys.stderr)
    return score(read_answers(dest))["total"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="Opt in only if your server is configured for local inference. A server can itself log or forward requests.",
    )
    parser.add_argument("dest", type=Path)
    parser.add_argument("--model", required=True, help="Installed model identifier")
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--tokens", type=int, default=4096)
    parser.add_argument("--timeout", type=int, default=360, help="Per request, seconds")
    a = parser.parse_args()
    try:
        print(json.dumps(run(a.dest, a.port, a.model, a.tokens, a.timeout), indent=2))
    except (ValueError, OSError, http.client.HTTPException) as err:
        parser.error(str(err))
