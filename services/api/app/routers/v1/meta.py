from fastapi import APIRouter

router = APIRouter(tags=["meta"])


@router.get("/meta")
async def meta() -> dict[str, str]:
    return {"service": "api"}
