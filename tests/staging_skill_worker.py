"""Smoke check the packaged trusted worker without using an application database."""
import argparse
import os
import sys
from private_ai.learning.skill_process import execute_isolated

ARTIFACT={"operations":["strip","casefold"],
          "cases":[{"input":" A ","expected":"a"}]}
POLICY={"operations":["strip","casefold"],"max_input":4096,"max_output":16384}


def denied(artifact,value,policy,reason):
    try:
        execute_isolated(artifact,value,policy)
    except ValueError as exc:
        if reason not in str(exc):
            raise AssertionError("Unexpected denial") from exc
    else:
        raise AssertionError("Expected execution denial")


def main(require_uid=None):
    if sys.platform!="linux":
        raise RuntimeError("Linux worker deployment required")
    if require_uid is not None and os.geteuid()!=require_uid:
        raise RuntimeError("Unexpected deployment worker identity")
    for value in (" A "," বাংলা Café Straße 😀 ","__import__('os')","😀"*4096):
        assert execute_isolated(ARTIFACT,value,POLICY)==value.strip().casefold()
    denied(ARTIFACT,"a"*11,dict(POLICY,max_input=10),"Policy input")
    denied(ARTIFACT,"abc",dict(POLICY,max_output=2),"Policy output")
    denied(ARTIFACT,"a",dict(POLICY,operations=["strip"]),"Operation denied")
    denied(dict(ARTIFACT,operations=["exec"]),"a",POLICY,"Unsupported operation")
    print("Packaged restricted skill worker smoke checks passed")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--require-uid",type=int)
    main(parser.parse_args().require_uid)
