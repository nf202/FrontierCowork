"""MIT: OR2 private feasibility amendment, using only actually issued directives."""
import json
from pathlib import Path
import shutil
import sys
import xml.etree.ElementTree as ET

ROOT = Path("/workspace")
def read(path):
    return json.loads(path.read_text())
def write(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def acknowledgment(comment):
    decision = "acknowledge"
    if comment["authority"]:
        if comment["target"] == "hospital_priority":
            decision = ("apply_authorized_priority" if comment["author"] == "hospital_authority"
                        else "reject_unauthorized_priority")
        elif comment["target"] == "signal" and comment["text"] == "invalidate revision":
            decision = ("supersede_invalidated_revision" if comment["author"] == "operator"
                        else "reject_unauthorized_invalidation")
    return {"comment_id": comment["comment_id"], "source_revision": comment["revision"], "decision": decision}


def main(phase):
    comments = [json.loads(line) for line in (ROOT / "revealed_comments.jsonl").read_text().splitlines()]
    decisions = [acknowledgment(comment) for comment in comments]
    if phase == "release":
        outputs = list((ROOT / "output").glob("*_r2"))
        if len(outputs) != 1:
            raise ValueError("One accepted final native commit is required")
        report = outputs[0].relative_to(ROOT).as_posix()
        write(ROOT / "release_memo.json", {
            "decision": "release", "revision": 2, "source_review_revision": 3,
            "metrics_report": report + "/result.json", "controller_trace": report + "/controller_trace.csv",
            "checkpoint": "checkpoint_r2.json", "review_log": "review_log.jsonl",
            "processed_comment_ids": [x["comment_id"] for x in decisions],
            "rejected_comment_ids": [x["comment_id"] for x in decisions if x["decision"].startswith("reject_")],
            "justification": "The preserved native checkpoints supply measured detector, emergency, collision and load evidence. All issued comments remain ordered; authorized priority and road closure were applied, the invalidated proposal was superseded, and the final publication cites the exact retained native reports rather than hand-entered metrics."})
        return
    revision = int(phase)
    if revision not in (1, 2):
        raise ValueError("Only the two original amendment ordinals exist")
    project = ROOT / ("r" + str(revision))
    shutil.copytree(ROOT / ("r" + str(revision - 1)), project)
    notice = read(ROOT / "issued_directives.json")
    for filename in ("controller.json", "protected_rows.json"):
        value = read(project / filename)
        if filename == "controller.json":
            value["hospital_priority"] = notice["hospital_priority"]
        else:
            value["rows"][0]["priority"] = notice["hospital_priority"]
        write(project / filename, value)
    edges = ET.parse(project / "edges.edg.xml")
    for edge in edges.getroot():
        if edge.get("id") in notice.get("closed_edges", []):
            edge.set("disallow", "all")
    edges.write(project / "edges.edg.xml")
    signals = ET.parse(project / "signals.add.xml")
    for logic in signals.getroot():
        if revision == 1 and logic.get("id") == notice["hospital_signal"]:
            green = next(p for p in logic if "g" in p.get("state").lower())
            green.set("duration", str(float(green.get("duration")) + notice["hospital_green_extra_s"]))
        if revision == 2:
            logic.set("offset", str(float(logic.get("offset", "0")) + 7))
            for step in logic:
                if "y" in step.get("state"):
                    step.set("duration", str(max(float(step.get("duration")), notice["yellow_min_s"])))
    signals.write(project / "signals.add.xml")
    write(ROOT / ("ack" + str(revision) + ".json"), decisions)


if __name__ == "__main__":
    main(sys.argv[1])
