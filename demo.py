"""Run the local synthetic demonstration in a temporary directory."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TASK = ROOT / "examples" / "sum-squares.json"


def invoke(*args, expected=0):
    completed = subprocess.run([sys.executable, "-B", str(ROOT / "bridge.py"), *map(str, args)],
                               capture_output=True, text=True, encoding="utf-8", timeout=15)
    if completed.returncode != expected:
        raise RuntimeError(f"Unexpected exit status for {args[0]}: {completed.returncode}")
    return json.loads(completed.stdout) if expected == 0 else {"refused": True}


def main():
    with tempfile.TemporaryDirectory() as temp:
        db = Path(temp) / "demo.sqlite"
        reviewed = invoke("preview", TASK)
        assert not db.exists()
        invoke("init", db)
        denied = invoke("run", db, TASK, expected=1)
        invoke("approve", db, TASK, "--sha256", reviewed["task_sha256"])
        first = invoke("run", db, TASK)
        replay = invoke("run", db, TASK)
        state = invoke("status", db, "demo-001")
        assert denied["refused"] and not first["replayed"] and replay["replayed"]
        assert first["receipt"] == replay["receipt"]
        assert first["receipt"]["result"]["sum_squares"] == 332833500
        assert state["attempts"] == 1 and state["state"] == "completed"
        print(json.dumps({"demo": "PASS", "unapproved_refused": True,
                          "preview_writes": False, "replay_no_new_attempt": True,
                          "receipt": first["receipt"], "state": state}, indent=2))


if __name__ == "__main__":
    main()
