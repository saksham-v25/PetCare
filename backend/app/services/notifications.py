from datetime import datetime, timezone
import uuid
from typing import Any, Dict, Optional

from app.db import db


async def create_notification(
    user_id: str,
    title: str,
    message: str,
    kind: str = "info",
    meta: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    doc = {
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "title": title,
        "message": message,
        "kind": kind,
        "read": False,
        "meta": meta or {},
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.notifications.insert_one(doc.copy())
    return doc

