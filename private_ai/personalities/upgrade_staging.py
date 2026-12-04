"""Local operator-only staging for allowlisted CSS theme variables.

No repository writes, shell commands, network access, or deployment.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sqlite3
import tempfile

from private_ai.personalities.upgrade_development import latest_plan
from private_ai.research.read_snapshot import read_snapshot

MAX_SOURCE=512*1024
MAX_FILES=8

def _sha(data):
    return hashlib.sha256(data).hexdigest()

def _approved(db_path,account,cid,draft_id,plan_id,digest):
    uri=Path(db_path).resolve(strict=True).as_uri()+"?mode=ro"
    con=sqlite3.connect(uri,uri=True)
    try:
        with read_snapshot(con):
            account_row=con.execute("""SELECT 1 FROM main_admin_identity ma JOIN auth_accounts a ON a.id=ma.account_id
                JOIN ai_control ctl ON ctl.id=1 AND ctl.paused=0
                WHERE ma.id=1 AND a.id=? AND a.disabled=0 AND a.role='admin'""",(account,)).fetchone()
            owns_draft=con.execute("""SELECT 1 FROM ai_upgrade_chat_drafts d JOIN conversation_metadata m
                ON m.conversation_id=d.conversation_id JOIN conversations c ON c.id=m.conversation_id
                WHERE d.id=? AND d.conversation_id=? AND d.account_id=? AND m.owner_account_id=?
                AND m.deleted_at IS NULL AND c.archived=0""",(draft_id,cid,account,account)).fetchone()
            plan=latest_plan(con,draft_id,account) if account_row and owns_draft else None
            if not plan or plan["id"]!=plan_id or plan["digest"]!=digest or plan["status"]!="approved_for_staging":
                raise ValueError("Current exact development approval required")
            return plan
    finally:
        con.close()

def _path(root,name):
    if not isinstance(name,str) or not re.fullmatch(r"apps/static/(?:[a-zA-Z0-9_-]+/)*[a-zA-Z0-9_-]+\.css",name):
        raise ValueError("Only existing app stylesheets may be staged")
    path=root
    for part in name.split("/"):
        path=path/part
        if path.is_symlink():
            raise ValueError("Symlinked sources are not allowed")
    if not path.is_file():
        raise ValueError("Approved stylesheet does not exist")
    return path

def _read_base(path):
    with path.open("rb") as fd:
        data=fd.read(MAX_SOURCE+1)
    if not data or len(data)>MAX_SOURCE:
        raise ValueError("Stylesheet exceeds the size limit")
    data.decode("utf-8",errors="strict")
    return data

def _theme_variables(variables):
    if not isinstance(variables,dict) or not 1<=len(variables)<=16 or any(not isinstance(k,str) for k in variables):
        raise ValueError("Supply one to sixteen theme variables")
    result=[]
    for key,value in sorted(variables.items()):
        if not isinstance(key,str) or not re.fullmatch(r"--[a-z][a-z0-9-]{0,39}",key):
            raise ValueError("Invalid CSS theme variable")
        if not isinstance(value,str) or not re.fullmatch(r"(?:#[0-9A-Fa-f]{6}|#[0-9A-Fa-f]{3}|(?:0|[1-9][0-9]?)px)",value):
            raise ValueError("Use simple hex colors or pixel sizes from 0 to 99")
        result.append(f"  {key}: {value.lower()};")
    return ("\n/* VisionScale staged theme variables */\n:root {\n"+"\n".join(result)+"\n}\n").encode()

def stage(db_path,account,cid,draft_id,plan_id,digest,source_root,output_parent,patch):
    ids=(cid,draft_id,plan_id)
    if type(account) is not int or not all(isinstance(x,str) and re.fullmatch(r"[0-9a-f]{32}",x) for x in ids) or not isinstance(digest,str) or not re.fullmatch(r"[0-9a-f]{64}",digest):
        raise ValueError("Invalid approval identifiers")
    root=Path(source_root).resolve(strict=True);parent=Path(output_parent).resolve(strict=True)
    if not root.is_dir() or not parent.is_dir() or parent.is_relative_to(root):
        raise ValueError("Staging output must be outside the working repository")
    plan=_approved(db_path,account,cid,draft_id,plan_id,digest)
    if plan["target"] not in ("website","admin_dashboard"):
        raise ValueError("This staging tool only supports website or Admin dashboard themes")
    if not isinstance(patch,dict) or set(patch)!={"files"} or not isinstance(patch["files"],list) or not 1<=len(patch["files"])<=MAX_FILES:
        raise ValueError("Invalid staging manifest")
    prepared={}
    for item in patch["files"]:
        if not isinstance(item,dict) or set(item)!={"path","base_sha256","variables"}:
            raise ValueError("Invalid staging entry")
        name=item["path"]
        source=_path(root,name)
        if name in prepared:
            raise ValueError("Duplicate staging path")
        original=_read_base(source)
        if item["base_sha256"]!=_sha(original):
            raise ValueError("Source file does not match the reviewed starting version")
        staged=original+_theme_variables(item["variables"])
        if len(staged)>MAX_SOURCE:
            raise ValueError("Staged file exceeds the size limit")
        prepared[name]=(original,staged)
    if set(prepared)!=set(plan["files"]):
        raise ValueError("Staging paths must match the exact approved plan")
    bundle=Path(tempfile.mkdtemp(prefix="vision-theme-stage-",dir=parent))
    try:
        checks=[]
        for name,(original,staged) in prepared.items():
            backup=bundle/"before"/name
            candidate=bundle/"candidate"/name
            for location,data in ((backup,original),(candidate,staged)):
                location.parent.mkdir(parents=True,exist_ok=True)
                location.write_bytes(data)
            if backup.read_bytes()!=original or candidate.read_bytes()!=staged or _read_base(_path(root,name))!=original:
                raise ValueError("Staging or rollback copy did not match its expected bytes")
            checks.append({"path":name,"before_sha256":_sha(original),"candidate_sha256":_sha(staged),
                           "rollback_copy_verified":True,"original_unchanged":True})
        _approved(db_path,account,cid,draft_id,plan_id,digest)
        report={"approved_plan_digest":digest,"implementer":plan["implementer"],
                "status":"staged_for_review","validated_files":checks,"generated_code_executed":False,
                "deployment_authorized":False,"browser_tests_run":False}
        (bundle/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")
        return bundle,report
    except BaseException:
        shutil.rmtree(bundle)
        raise

def main():
    parser=argparse.ArgumentParser(description="Stage approved static theme changes in a separate local folder.")
    parser.add_argument("--db",required=True)
    parser.add_argument("--admin-id",required=True,type=int)
    parser.add_argument("--chat-id",required=True)
    parser.add_argument("--draft-id",required=True)
    parser.add_argument("--plan-id",required=True)
    parser.add_argument("--digest",required=True)
    parser.add_argument("--source",required=True)
    parser.add_argument("--output-parent",required=True)
    parser.add_argument("patch",type=Path)
    options=parser.parse_args()
    try:
        with options.patch.open("rb") as file:
            raw=file.read(32769)
        if len(raw)>32768:
            raise ValueError("Staging manifest exceeds its size limit")
        output,report=stage(options.db,options.admin_id,options.chat_id,options.draft_id,
                            options.plan_id,options.digest,options.source,options.output_parent,json.loads(raw))
    except (ValueError,OSError,sqlite3.Error) as exc:
        parser.exit(2,f"Staging refused: {exc}\n")
    print(json.dumps({"bundle":str(output),"report":report},sort_keys=True))

if __name__=="__main__":
    main()
