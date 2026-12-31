"""Offline robotics workflow reference. Uses observations and emits job state."""

import argparse
from dataclasses import dataclass, asdict
import json
from pathlib import Path


@dataclass
class Job:
    """State for one job. The physical controller owns motion and interlocks."""
    state: str = "queued"
    last_observation: float = -1
    started: float | None = None
    last_reason: str = "Waiting for authorization"


def observe(job, timestamp, event, *, timeout, matching_evidence=False):
    if timestamp <= job.last_observation:
        return
    job.last_observation = timestamp
    if job.state in ("complete", "held"):
        return
    if event in ("blocked", "sensor_lost"):
        job.state, job.last_reason = "held", event
    elif job.started is not None and timestamp - job.started >= timeout:
        job.state, job.last_reason = "held", "deadline exceeded"
    elif event == "authorise" and job.state == "queued":
        job.state, job.last_reason = "authorised", "site controller authorised request"
    elif event == "start" and job.state == "authorised":
        job.state, job.started, job.last_reason = "running", timestamp, "start observed"
    elif event == "finished_motion" and job.state == "running":
        job.state, job.last_reason = "awaiting evidence", "check downstream result"
    elif event == "observed_result" and job.state == "awaiting evidence":
        if matching_evidence:
            job.state, job.last_reason = "complete", "independent result matched"
        else:
            job.state, job.last_reason = "held", "result needs manual reconciliation"


def main():
    arguments = argparse.ArgumentParser(description=__doc__)
    arguments.add_argument("--config", required=True, type=Path)
    arguments.add_argument("--demo", action="store_true")
    arguments.add_argument("--fault", action="store_true", help="inject a blocked station")
    args = arguments.parse_args()
    if not args.demo:
        arguments.error("choose --demo to replay the local sample")
    data = json.loads(args.config.read_text())
    timeout, cycle = float(data["timeoutSeconds"]), float(data["expectedCycleSeconds"])
    if timeout <= cycle or cycle <= 0:
        arguments.error("expected cycle must be positive and shorter than the timeout")
    job = Job()
    trace = [(0, "authorise"), (1, "start"),
             (1 + cycle * .58, "blocked" if args.fault else "tick"),
             (1 + cycle, "finished_motion"), (1 + cycle * 1.1, "observed_result")]
    for timestamp, event in trace:
        observe(job, timestamp, event, timeout=timeout, matching_evidence=True)
        print(json.dumps({"application": data["application"], "event": event, **asdict(job)}))


if __name__ == "__main__":
    main()
