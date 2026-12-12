from fastapi import APIRouter

from app.api.routes import auth, catalog, recommendations, stats, voice, wallet

router = APIRouter(prefix="/api/v1")
router.include_router(auth.router, tags=["auth"])
router.include_router(catalog.router, tags=["catalog"])
router.include_router(recommendations.router, tags=["recommendations"])
router.include_router(wallet.router, tags=["wallet"])
router.include_router(stats.router, tags=["stats"])
router.include_router(voice.router, tags=["voice"])
