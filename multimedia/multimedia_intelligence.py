"""Multimedia production manifests; no external engine execution."""
from private_ai.learning.learning_intelligence import clean
CAPABILITIES=("text_to_image","image_to_image","image_edit","text_to_video","image_to_video","video_edit","movie","story","animation","tts","stt","voice_clone","music","audio_edit","lip_sync","face_single","face_multi","education","graphic_design","3d","architecture","render","export")
SENSITIVE={"voice_clone","face_single","face_multi","lip_sync"}
REFS={"plan":"plans","workflow":"workflows","automation":"automation_tasks","agents":"agent_runs"}
def validate(con,d):
    if not isinstance(d,dict): raise ValueError("Object required")
    cap=d.get("capability")
    if cap not in CAPABILITIES: raise ValueError("Invalid capability")
    engine=d.get("engine_id")
    if type(engine) is not int or not 1<=engine<=2**63-1: raise ValueError("Invalid engine")
    row=con.execute("SELECT capability FROM media_engines WHERE id=?",(engine,)).fetchone()
    if not row or row[0]!=cap: raise ValueError("Engine capability mismatch")
    scenes=d.get("scenes",[]); assets=d.get("assets",[]); refs=d.get("references",[])
    if not all(isinstance(x,list) for x in (scenes,assets,refs)) or len(scenes)>100 or len(assets)>50 or len(refs)>10: raise ValueError("Manifest limits exceeded")
    scene_list=[]
    for s in scenes:
        if not isinstance(s,dict) or type(s.get("seconds")) is not int or not 1<=s["seconds"]<=3600: raise ValueError("Invalid scene")
        scene_list.append(dict(title=clean(s.get("title"),200),description=clean(s.get("description"),1000),seconds=s["seconds"]))
    asset_list=[]
    for x in assets:
        if not isinstance(x,dict): raise ValueError("Invalid asset")
        asset_list.append(dict(label=clean(x.get("label"),200),kind=clean(x.get("kind"),40)))
    for x in refs:
        if not isinstance(x,dict) or not isinstance(x.get("origin"),str) or x["origin"] not in REFS or type(x.get("id")) is not int or not 1<=x["id"]<=2**63-1: raise ValueError("Invalid reference")
        if not con.execute("SELECT 1 FROM "+REFS[x["origin"]]+" WHERE id=?",(x["id"],)).fetchone(): raise ValueError("Missing reference")
    fmt=d.get("format")
    if fmt not in ("png","jpg","webp","mp4","webm","wav","mp3","flac","glb","obj","pdf","svg"): raise ValueError("Invalid export format")
    return dict(title=clean(d.get("title"),200),capability=cap,engine_id=engine,script=clean(d.get("script"),8000),scenes=scene_list,assets=asset_list,references=refs,format=fmt,duration_seconds=sum(s["seconds"] for s in scene_list),consent_required=cap in SENSITIVE,execution_enabled=False)
