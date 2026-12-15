"""Demonstrate an imported synthetic business task with local approval."""
import json
import tempfile
from pathlib import Path

import bridge
import github_transport

ROOT = Path(__file__).resolve().parent
FIXTURE = ROOT / "examples" / "github-sales-comment.json"


def main():
    # This fixture is synthetic. No network, no live model, no credentials.
    data = github_transport.decode_json(FIXTURE.read_bytes())
    imported = github_transport.inspect_comment(data, "example-owner/example-bridge", 124, 7, 42)
    task = imported["task"]
    assert imported["approved"] is False and imported["executed"] is False
    # Automatic approval is strictly confined to the checked-in synthetic fixture.
    assert task == bridge.load_task(ROOT / "examples" / "sales-summary.json")
    with tempfile.TemporaryDirectory() as folder:
        db = Path(folder) / "state.sqlite"
        bridge.init(db)
        try:
            bridge.run(db, task)
        except bridge.BridgeError:
            refused = True
        else:
            raise RuntimeError("Unapproved execution must be refused")
        bridge.approve(db, task, imported["task_sha256"])
        first = bridge.run(db, task)
        repeated = bridge.run(db, task)
        receipt = first["receipt"]
        assert not first["replayed"] and repeated["replayed"]
        assert repeated["receipt"] == receipt and bridge.verify_receipt(task, receipt)
        assert receipt["result"]["total_revenue_minor"] == 1945000
        assert receipt["result"]["total_units"] == 250
        assert receipt["result"]["top_products"] == ["product-b"]
        print(json.dumps({"demo": "PASS", "source": "offline_fixture_unverified",
                          "unapproved_refused": refused, "replay_no_new_attempt": True,
                          "receipt": receipt}, indent=2))


if __name__ == "__main__":
    main()
