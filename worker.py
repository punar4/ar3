"""Runs AR3's scheduled retries when they're due.

python worker.py --once        # run due jobs once and exit (good for a cron job)
python worker.py               # keep running, checking every 60 seconds

Each job was approved by a named person, is re-checked before it runs (approval still valid,
order unchanged, not already captured), and is claimed atomically so two workers never run the
same job. A job whose outcome is unclear goes to 'needs_review', never to a blind retry.
"""

import argparse
import logging
import time

import actions
import ledger as lg

log = logging.getLogger("ar3.worker")


def run_due(ledger: lg.Ledger) -> int:
    done = 0
    stuck = ledger.sweep_stuck()
    if stuck:
        log.warning("%s job(s) were left running by a stopped worker; sent to review", stuck)
    for job in ledger.claim_due():
        try:
            result = actions.run_job(job, ledger)
            status = "done" if result.ok else ("needs_review" if result.needs_review else "failed")
            ledger.finish_job(job["id"], status, {"summary": result.summary,
                                                  "paypal_status": result.paypal_status})
        except Exception as error:   # never leave a job stuck in 'running'
            log.exception("job %s crashed", job["id"])
            ledger.finish_job(job["id"], "needs_review", {"error": type(error).__name__})
        done += 1
    return done


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--every", type=int, default=60, help="seconds between checks")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    ledger = lg.default_ledger()
    while True:
        n = run_due(ledger)
        if n:
            log.info("ran %d job(s)", n)
        if args.once:
            break
        time.sleep(args.every)


if __name__ == "__main__":
    main()
