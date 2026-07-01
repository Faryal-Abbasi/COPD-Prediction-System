"""
Doctors routes - Find nearby pulmonologists / lung doctors
"""
from fastapi import APIRouter, HTTPException, Depends, Query
from app.services.maps_service import maps_service
from app.middleware.auth import get_current_user

router = APIRouter(prefix="/api/doctors", tags=["Nearby Doctors"])


@router.get("/nearby")
async def find_nearby_doctors(
    lat: float = Query(..., description="User latitude"),
    lng: float = Query(..., description="User longitude"),
    radius: int = Query(10000, ge=1000, le=50000, description="Search radius in meters"),
    keyword: str = Query("pulmonologist lung doctor COPD", description="Search keywords"),
    current_user: dict = Depends(get_current_user),
):
    """
    Find nearby pulmonologists and lung doctors using Google Maps.
    Requires user's current location (latitude, longitude).
    """
    result = await maps_service.find_nearby_doctors(
        latitude=lat,
        longitude=lng,
        radius=radius,
        keyword=keyword,
    )
    return result


@router.get("/details/{place_id}")
async def get_doctor_details(
    place_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Get detailed information about a specific doctor/clinic."""
    result = await maps_service.get_place_details(place_id)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.get("/photo")
async def get_doctor_photo(
    photo_reference: str = Query(..., description="Google Places photo reference"),
    max_width: int = Query(400, description="Max photo width"),
    current_user: dict = Depends(get_current_user),
):
    """Get photo URL for a doctor/clinic."""
    url = maps_service.get_photo_url(photo_reference, max_width)
    if not url:
        raise HTTPException(status_code=400, detail="Invalid photo reference or API key not configured")
    return {"photo_url": url}
