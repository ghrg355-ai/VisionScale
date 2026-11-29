"""Explicit operator-run bounded scheduling and worker cycle."""
from .scheduler import tick
from .job_queue import run_one,expire_interrupted_jobs

def cycle(con,*,provider,fetcher,allow_network=False,limit=5):
    if allow_network is not True:
        raise PermissionError("Network supervision disabled")
    if type(limit) is not int or not 1<=limit<=5:
        raise ValueError("Invalid cycle limit")
    expired=expire_interrupted_jobs(con)
    scheduled=tick(con,limit=limit)
    processed=[]
    for _ in range(limit):
        jid=run_one(con,provider=provider,fetcher=fetcher,allow_network=True)
        if jid is None:
            break
        processed.append(jid)
    return {"expired":expired,"scheduled":scheduled,"processed":processed}
