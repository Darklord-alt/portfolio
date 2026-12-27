"""Run the Approval Desk wow moment in the terminal: python -m desk.demo_cli"""

import time

from desk.desk import Desk

ASK_15 = (
    "Our manager agreed 15% off for a two-year contract.\n"
    'ACTION: apply_discount {"account": "nordvik-cold", "percent": 15}\n'
)


def wait_for_waiting(desk):
    while not any(a.status == "waiting" for a in desk.approvals):
        time.sleep(0.05)
    return next(a for a in desk.approvals if a.status == "waiting")


def run(desk, approve):
    job = desk.submit(ASK_15, "nordvik-cold")
    waiting = wait_for_waiting(desk)
    print(f"  In the manager inbox: {waiting.summary}  (request finished yet? {job.done})")
    desk.decide(waiting.id, approve)
    desk.wait_for_job(job)
    print(f"  Manager clicked {'APPROVE' if approve else 'REJECT'} -> discounts given: {job.result.discounts}")
    for line in job.result.log:
        print(f"    log: {line}")


if __name__ == "__main__":
    print("Request 1: customer asks for 15% off")
    run(Desk(), approve=True)
    print("Request 2: same ask, different manager decision")
    run(Desk(), approve=False)
