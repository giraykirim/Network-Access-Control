from fastapi import FastAPI, Depends, Request, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from typing import Dict, Any, List
from datetime import datetime, timezone

from database import get_db, engine, Base
from redis_client import get_redis
from models import RadCheck, RadReply, RadUserGroup, RadGroupReply, RadAcct
from utils import verify_password, check_rate_limit
import redis.asyncio as redis
import traceback

app = FastAPI(title="NAC Policy Engine")

async def get_raw_body(request: Request) -> Dict[str, Any]:
    try:
        raw = await request.json()
        parsed = {}
        for k, v in raw.items():
            if isinstance(v, list) and len(v) > 0:
                v = v[0]
            if isinstance(v, dict):
                inner_v = v.get('value')
                if isinstance(inner_v, list) and len(inner_v) > 0:
                    v = inner_v[0]
                else:
                    v = inner_v
            parsed[k] = v
        return parsed
    except Exception:
        return {}

@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

@app.post("/auth")
async def authenticate(
    request: Request,
    body: dict = Depends(get_raw_body),
    db: AsyncSession = Depends(get_db),
    redis_client: redis.Redis = Depends(get_redis)
):
    """
    FreeRADIUS rlm_rest tarafından çağırılır.
    """
    username = body.get("User-Name")
    password = body.get("User-Password")
    calling_station_id = body.get("Calling-Station-Id")

    # MAB fallback
    if not username and calling_station_id:
        username = calling_station_id

    if not username:
        raise HTTPException(status_code=400, detail="Missing identifier")

    result = await db.execute(select(RadCheck).where(RadCheck.username == username))
    user_attrs = result.scalars().all()

    if not user_attrs:
        await check_rate_limit(redis_client, f"auth_fail_{username}")
        # RFC standardına uygun 401 Reject
        raise HTTPException(status_code=401, detail="User not found")

    user_pass_db = None
    is_mab = False
    for attr in user_attrs:
        if attr.attribute in ("Cleartext-Password", "Crypt-Password"):
            user_pass_db = attr.value
        if attr.attribute == "Auth-Type" and attr.value == "Accept":
            is_mab = True

    # 1) MAB Authentication
    if is_mab:
        return {"control:Auth-Type": "Accept"}
        
    # 2) PAP / CHAP Authentication
    if password and user_pass_db:
        if password == user_pass_db or verify_password(password, user_pass_db):
            return {"control:Auth-Type": "Accept"}
            
    await check_rate_limit(redis_client, f"auth_fail_{username}")
    raise HTTPException(status_code=401, detail="Authentication Failed")

@app.post("/authorize")
async def authorize(
    request: Request,
    body: dict = Depends(get_raw_body),
    db: AsyncSession = Depends(get_db)
):
    """
    Kullanıcının VLAN, Bandwidth vb. izinlerini döner.
    """
    username = body.get("User-Name", "")
    if not username:
        return {}

    reply_attrs = {}

    ur_result = await db.execute(select(RadReply).where(RadReply.username == username))
    for ur in ur_result.scalars().all():
        reply_attrs[f"reply:{ur.attribute}"] = ur.value

    ug_result = await db.execute(select(RadUserGroup).where(RadUserGroup.username == username))
    groups = ug_result.scalars().all()
    
    for g in groups:
        gr_result = await db.execute(select(RadGroupReply).where(RadGroupReply.groupname == g.groupname))
        for gr in gr_result.scalars().all():
            reply_attrs[f"reply:{gr.attribute}"] = gr.value

    # Her senaryoda (PAP veya MAB) önce /auth'ın çağırılması için:
    reply_attrs["control:Auth-Type"] = "REST"

    return reply_attrs

@app.post("/accounting")
async def accounting(
    request: Request,
    body: dict = Depends(get_raw_body),
    db: AsyncSession = Depends(get_db),
    redis_client: redis.Redis = Depends(get_redis)
):
    """
    Ağdaki session kullanım verilerini işler.
    """
    status_type = body.get("Acct-Status-Type")
    session_id = body.get("Acct-Session-Id", "")
    username = body.get("User-Name", "")

    if not session_id or not username:
        return {}

    now = datetime.now(timezone.utc)

    result = await db.execute(select(RadAcct).where(RadAcct.acctsessionid == session_id))
    record = result.scalars().first()

    if status_type == "Start":
        if not record:
            new_record = RadAcct(
                acctsessionid=session_id,
                username=username,
                acctstarttime=now,
                nasipaddress=body.get("NAS-IP-Address"),
                acctauthentic=body.get("Acct-Authentic")
            )
            db.add(new_record)
        await redis_client.setex(f"session:{session_id}", 86400, username)

    elif status_type == "Interim-Update":
        if record:
            record.acctupdatetime = now
            try:
                record.acctinputoctets = int(body.get("Acct-Input-Octets", 0))
                record.acctoutputoctets = int(body.get("Acct-Output-Octets", 0))
            except ValueError:
                pass
        await redis_client.setex(f"session:{session_id}", 86400, username)

    elif status_type == "Stop":
        if record:
            record.acctstoptime = now
            try:
                record.acctsessiontime = int(body.get("Acct-Session-Time", 0))
                record.acctinputoctets = int(body.get("Acct-Input-Octets", record.acctinputoctets or 0))
                record.acctoutputoctets = int(body.get("Acct-Output-Octets", record.acctoutputoctets or 0))
            except ValueError:
                pass
            record.acctterminatecause = body.get("Acct-Terminate-Cause", "")
        await redis_client.delete(f"session:{session_id}")

    try:
        await db.commit()
    except Exception as e:
        traceback.print_exc()

    return {}

@app.get("/users")
async def get_users(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(RadCheck.username).distinct())
    users = result.scalars().all()
    return {"users": users}

@app.get("/sessions/active")
async def get_active_sessions(redis_client: redis.Redis = Depends(get_redis)):
    keys = await redis_client.keys("session:*")
    sessions = []
    for key in keys:
        username = await redis_client.get(key)
        sessions.append({"session_id": key.replace("session:", ""), "username": username})
    return {"active_sessions": sessions}
