"""
Google Maps Service - Find nearby doctors/pulmonologists
"""
import httpx
from typing import Dict, List, Optional
from app.config import settings


class MapsService:
    """Service to find nearby doctors using Google Places API."""

    BASE_URL = "https://maps.googleapis.com/maps/api/place"

    def __init__(self):
        self.api_key = settings.GOOGLE_MAPS_API_KEY

    async def find_nearby_doctors(
        self,
        latitude: float,
        longitude: float,
        radius: int = 10000,  # 10km default
        keyword: str = "pulmonologist lung doctor COPD",
    ) -> Dict:
        """
        Find nearby pulmonologists / lung doctors using Google Places API.

        Args:
            latitude: User's latitude
            longitude: User's longitude
            radius: Search radius in meters (default 10km)
            keyword: Search keywords

        Returns:
            dict with list of nearby doctors
        """
        if not self.api_key or self.api_key == "YOUR_GOOGLE_MAPS_API_KEY_HERE":
            return {
                "doctors": [],
                "total": 0,
                "message": "Google Maps API key not configured. Please set GOOGLE_MAPS_API_KEY in .env",
            }

        try:
            url = f"{self.BASE_URL}/nearbysearch/json"
            params = {
                "location": f"{latitude},{longitude}",
                "radius": radius,
                "keyword": keyword,
                "type": "doctor",
                "key": self.api_key,
            }

            async with httpx.AsyncClient() as client:
                response = await client.get(url, params=params, timeout=10.0)
                data = response.json()

            if data.get("status") != "OK":
                return {
                    "doctors": [],
                    "total": 0,
                    "message": f"Google API returned: {data.get('status', 'UNKNOWN')}",
                }

            doctors = []
            for place in data.get("results", []):
                doctor = {
                    "name": place.get("name", "Unknown"),
                    "address": place.get("vicinity", "Address not available"),
                    "rating": place.get("rating", 0.0),
                    "total_ratings": place.get("user_ratings_total", 0),
                    "is_open": place.get("opening_hours", {}).get("open_now", None),
                    "location": {
                        "lat": place["geometry"]["location"]["lat"],
                        "lng": place["geometry"]["location"]["lng"],
                    },
                    "place_id": place.get("place_id", ""),
                    "types": place.get("types", []),
                }

                # Add photo reference if available
                photos = place.get("photos", [])
                if photos:
                    doctor["photo_reference"] = photos[0].get("photo_reference", "")
                else:
                    doctor["photo_reference"] = ""

                doctors.append(doctor)

            # Sort by rating (highest first)
            doctors.sort(key=lambda x: (x["rating"] or 0), reverse=True)

            return {
                "doctors": doctors,
                "total": len(doctors),
                "message": "Success",
            }

        except httpx.TimeoutException:
            return {"doctors": [], "total": 0, "message": "Google Maps API request timed out"}
        except Exception as e:
            return {"doctors": [], "total": 0, "message": f"Error: {str(e)}"}

    async def get_place_details(self, place_id: str) -> Dict:
        """Get detailed information about a specific doctor/clinic."""
        if not self.api_key or self.api_key == "YOUR_GOOGLE_MAPS_API_KEY_HERE":
            return {"error": "API key not configured"}

        try:
            url = f"{self.BASE_URL}/details/json"
            params = {
                "place_id": place_id,
                "fields": "name,formatted_address,formatted_phone_number,website,rating,reviews,opening_hours,geometry",
                "key": self.api_key,
            }

            async with httpx.AsyncClient() as client:
                response = await client.get(url, params=params, timeout=10.0)
                data = response.json()

            if data.get("status") != "OK":
                return {"error": f"Google API returned: {data.get('status')}"}

            result = data.get("result", {})
            return {
                "name": result.get("name", ""),
                "address": result.get("formatted_address", ""),
                "phone": result.get("formatted_phone_number", ""),
                "website": result.get("website", ""),
                "rating": result.get("rating", 0),
                "location": result.get("geometry", {}).get("location", {}),
                "opening_hours": result.get("opening_hours", {}).get("weekday_text", []),
                "reviews": [
                    {
                        "author": r.get("author_name", ""),
                        "rating": r.get("rating", 0),
                        "text": r.get("text", ""),
                        "time": r.get("relative_time_description", ""),
                    }
                    for r in result.get("reviews", [])[:5]
                ],
            }

        except Exception as e:
            return {"error": str(e)}

    def get_photo_url(self, photo_reference: str, max_width: int = 400) -> str:
        """Generate a Google Places photo URL."""
        if not photo_reference or not self.api_key:
            return ""
        return (
            f"{self.BASE_URL}/photo"
            f"?maxwidth={max_width}"
            f"&photo_reference={photo_reference}"
            f"&key={self.api_key}"
        )


# Singleton
maps_service = MapsService()
