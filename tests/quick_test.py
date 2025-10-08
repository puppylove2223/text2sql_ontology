import json
import subprocess
import sys
from typing import Any, Dict


def run_request(request: Dict[str, Any]) -> Dict[str, Any]:
    # Start server
    proc = subprocess.Popen(
        [sys.executable, "-u", "mcp_server.py"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    try:
        # Read handshake
        handshake = proc.stdout.readline().strip()
        # Send request
        proc.stdin.write(json.dumps(request) + "\n")
        proc.stdin.flush()
        # Read response line
        response_line = proc.stdout.readline().strip()
        try:
            response = json.loads(response_line)
        except Exception:
            response = {"raw": response_line}
        return response
    finally:
        try:
            proc.stdin.close()
        except Exception:
            pass
        proc.terminate()
        try:
            proc.wait(timeout=2)
        except Exception:
            proc.kill()


def main() -> None:
    if len(sys.argv) < 2:
        print("usage: python tests/quick_test.py [echo <text> | sql <query>]", file=sys.stderr)
        sys.exit(2)

    mode = sys.argv[1]
    if mode == "echo":
        text = " ".join(sys.argv[2:])
        req = {"id": 1, "method": "echo", "params": {"text": text}}
    elif mode == "sql":
        query = " ".join(sys.argv[2:])
        req = {"id": 2, "method": "sql", "params": {"query": query}}
    else:
        print("unknown mode", file=sys.stderr)
        sys.exit(2)

    resp = run_request(req)
    print(json.dumps(resp))


if __name__ == "__main__":
    main()


