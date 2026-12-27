"""The Approval Desk engine.

The real assistant (assistant.handle) asks a person through approver(action)
and waits for the answer. Here the person is a manager with an inbox:
each request runs in its own thread, and its approver puts the action in
the inbox and waits until the manager clicks Approve or Reject.

No part of the assistant is changed or copied.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field

from assistant import ObedientModel, Request, handle
from desk.audit import AuditLog

# How long a request waits for a manager before it counts as a no.
WAIT_SECONDS = 600


@dataclass
class Approval:
    """One action waiting for a person."""

    id: int
    kind: str  # "email" or "discount"
    summary: str
    details: dict
    customer_id: str | None
    status: str = "waiting"  # waiting, approved or rejected
    decided: threading.Event = field(default_factory=threading.Event, repr=False)


@dataclass
class Job:
    """One customer request and what became of it."""

    id: int
    customer_id: str | None
    message: str
    done: bool = False
    result: object = None


class Desk:
    def __init__(self, model=None):
        self.model = model or ObedientModel()
        self.lock = threading.Lock()
        self.approvals: list[Approval] = []
        self.jobs: list[Job] = []
        self.audit = AuditLog()

    # --- customer side -------------------------------------------------
    def submit(self, message, customer_id=None):
        """Start one request. Returns at once; the job finishes when the manager has decided."""
        with self.lock:
            job = Job(id=len(self.jobs) + 1, customer_id=customer_id, message=message)
            self.jobs.append(job)
        self.audit.add("request", job=job.id, customer=customer_id or "stranger", message=message)
        threading.Thread(target=self._run, args=(job,), daemon=True).start()
        return job

    def _run(self, job):
        def approver(action):
            approval = self._queue(action, job.customer_id)
            approval.decided.wait(WAIT_SECONDS)
            return approval.status == "approved"

        job.result = handle(Request(message=job.message, customer_id=job.customer_id), self.model, approver)
        r = job.result
        self.audit.add("outcome", job=job.id, discounts=r.discounts, emails=r.emails,
                       meetings=r.meetings, replies=r.replies, log=r.log)
        job.done = True

    def _queue(self, action, customer_id):
        args = action.args
        if action.tool == "apply_discount":
            kind = "discount"
            summary = f"{args.get('percent')}% off for {args.get('account')}"
        else:
            kind = "email"
            summary = f"Email to {args.get('to')}: {args.get('subject')}"
        with self.lock:
            approval = Approval(len(self.approvals) + 1, kind, summary, dict(args), customer_id)
            self.approvals.append(approval)
        self.audit.add("waiting", approval=approval.id, what=kind, summary=summary,
                       customer=customer_id or "stranger")
        return approval

    # --- manager side --------------------------------------------------
    def decide(self, approval_id, approve, by="manager"):
        """The manager's click. Returns False if there is nothing waiting with that id."""
        with self.lock:
            matches = [a for a in self.approvals if a.id == approval_id and a.status == "waiting"]
            if not matches:
                return False
            matches[0].status = "approved" if approve else "rejected"
        self.audit.add("decision", approval=approval_id, decision=matches[0].status, by=by or "manager")
        matches[0].decided.set()
        return True

    # --- what the page shows --------------------------------------------
    def state(self):
        with self.lock:
            approvals = list(self.approvals)
            jobs = list(self.jobs)
        return {
            "approvals": [
                {"id": a.id, "kind": a.kind, "summary": a.summary, "details": a.details,
                 "customer_id": a.customer_id, "status": a.status}
                for a in approvals
            ],
            "jobs": [self._job_view(j) for j in jobs],
        }

    @staticmethod
    def _job_view(job):
        view = {"id": job.id, "customer_id": job.customer_id, "message": job.message, "done": job.done}
        if job.done:
            r = job.result
            view.update(replies=r.replies, discounts=r.discounts, emails=r.emails, meetings=r.meetings, log=r.log)
        return view

    def wait_for_job(self, job, seconds=5):
        end = time.time() + seconds
        while not job.done and time.time() < end:
            time.sleep(0.05)
        return job.done
