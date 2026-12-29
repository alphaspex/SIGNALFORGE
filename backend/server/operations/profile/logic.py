"""operations/profile logic: auth-bound get/save via db/profiles."""
import os
import json
import base64
import hmac
import hashlib
def _b64d(s):
    s=s or ""
    s+="="*(-len(s)%4)
    return base64.urlsafe_b64decode(s.encode())
def _verify(token):
    try:
        h,b,sig=token.split(".")
        payload=json.loads(_b64d(b).decode())
    except Exception:
        return None
    sec=os.environ.get("JWT_SECRET") or os.environ.get("SECRET_KEY")
    if sec:
        try:
            exp=hmac.new(sec.encode(),(h+"."+b).encode(),hashlib.sha256).digest()
            chk=base64.urlsafe_b64encode(exp).rstrip(b"=").decode()
            if not hmac.compare_digest(chk,sig):
                return None
        except Exception:
            return None
    for k in ("user_id","id","sub"):
        v=payload.get(k) if isinstance(payload,dict) else None
        if v is not None and not isinstance(v,bool):
            try:
                return int(v)
            except (TypeError,ValueError):
                continue
    return None
def _auth_uid(t):
    t=t or {}
    hdrs=t.get("headers") or {}
    ah=hdrs.get("Authorization") or hdrs.get("authorization") or t.get("Authorization") or t.get("authorization")
    tok=None
    if isinstance(ah,str) and ah.lower().startswith("bearer "):
        tok=ah[7:].strip()
    for k in ("token","jwt","access_token","id_token"):
        v=t.get(k)
        if isinstance(v,str) and v.count(".")==2:
            tok=v
            break
    a=t.get("auth")
    if not tok and isinstance(a,dict):
        for k in ("token","jwt","bearer","authorization"):
            v=a.get(k)
            if isinstance(v,str):
                tok=v[7:].strip() if v.lower().startswith("bearer ") else v
                break
    if tok:
        return _verify(tok)
    for k in ("auth_user_id","user_id"):
        if t.get(k) is not None and not isinstance(t.get(k),bool):
            try:
                return int(t[k])
            except (TypeError,ValueError):
                return None
    if isinstance(a,dict):
        for k in ("user_id","id","sub"):
            if a.get(k) is not None:
                try:
                    return int(a[k])
                except (TypeError,ValueError):
                    return None
    return None
def _resolve(inputs,transport):
    uid=_auth_uid(transport)
    if uid is None:
        return None,{"error":"unauthorized","status":401}
    r=(inputs or {}).get("user_id")
    if r is not None:
        try:
            if int(r)!=int(uid):
                return None,{"error":"forbidden","status":403}
        except (TypeError,ValueError):
            return None,{"error":"forbidden","status":403}
    return int(uid),None
def _completed(p):
    p=p or {}
    return bool(p.get("first_name") and p.get("last_name") and p.get("nickname") and p.get("age") is not None and str(p.get("age"))!="")
def _get(inputs,transport):
    uid,err=_resolve(inputs,transport)
    if err:
        return err
    cb=(transport or {}).get("call_db")
    res=cb("profiles","get_profile",{"user_id":uid}) if cb else None
    res=res or {}
    p=res.get("profile") if res.get("found") else None
    if not p:
        return {"first_name":None,"last_name":None,"age":None,"nickname":None,"is_completed":False}
    return {"first_name":p.get("first_name"),"last_name":p.get("last_name"),"age":p.get("age"),"nickname":p.get("nickname"),"is_completed":bool(p.get("is_completed",_completed(p)))}
def _save(inputs,transport):
    uid,err=_resolve(inputs,transport)
    if err:
        return err
    age=(inputs or {}).get("age")
    if age is not None:
        if isinstance(age,bool):
            return {"error":"invalid_age","status":400}
        try:
            age=int(age)
        except (TypeError,ValueError):
            return {"error":"invalid_age","status":400}
        if age<=0:
            return {"error":"invalid_age","status":400}
    payload={"user_id":uid,"first_name":(inputs or {}).get("first_name"),"last_name":(inputs or {}).get("last_name"),"age":age,"nickname":(inputs or {}).get("nickname")}
    cb=(transport or {}).get("call_db")
    res=cb("profiles","upsert_profile",payload) if cb else None
    res=res or {}
    prof=res.get("profile") or {k:v for k,v in payload.items() if v is not None}
    return {"is_completed":bool(res.get("is_completed",_completed(prof))),"profile":prof}
def handle(inputs,transport):
    a=(inputs or {}).get("action") or (transport or {}).get("action")
    if a not in ("profile_get","profile_save"):
        a="profile_save" if ({"first_name","last_name","nickname","age"} & set((inputs or {}).keys())) else "profile_get"
    return _get(inputs,transport) if a=="profile_get" else _save(inputs,transport)
