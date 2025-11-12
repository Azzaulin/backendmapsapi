# Paint Store Competition API
# Copy semua code ini dan save as main.py

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import requests
import os

app = FastAPI(title="Paint Store Competition API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class CompetitionRequest(BaseModel):
    location: str
    radius: int = 5000
    keyword: str = "paint store"

class CompetitionResponse(BaseModel):
    competition_score: float
    total_competitors: int
    average_rating: float
    density_level: str
    competitors: list

GOOGLE_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY", "YOUR_API_KEY_HERE")

@app.get("/")
def read_root():
    return {"message": "Paint Store Competition API is running"}

@app.post("/analyze-competition", response_model=CompetitionResponse)
def analyze_competition(request: CompetitionRequest):
    try:
        if "," not in request.location:
            geocode_url = f"https://maps.googleapis.com/maps/api/geocode/json?address={request.location}&key={GOOGLE_API_KEY}"
            geo_response = requests.get(geocode_url)
            geo_data = geo_response.json()
            
            if geo_data["status"] != "OK":
                raise HTTPException(status_code=400, detail="Invalid location")
            
            location = geo_data["results"][0]["geometry"]["location"]
            lat_lng = f"{location['lat']},{location['lng']}"
        else:
            lat_lng = request.location
        
        places_url = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"
        params = {
            "location": lat_lng,
            "radius": request.radius,
            "keyword": request.keyword,
            "key": GOOGLE_API_KEY
        }
        
        response = requests.get(places_url, params=params)
        data = response.json()
        
        if data["status"] not in ["OK", "ZERO_RESULTS"]:
            raise HTTPException(status_code=500, detail=f"API Error: {data['status']}")
        
        competitors = []
        total_rating = 0
        total_reviews = 0
        
        for place in data.get("results", []):
            competitor = {
                "name": place.get("name"),
                "rating": place.get("rating", 0),
                "user_ratings_total": place.get("user_ratings_total", 0),
                "vicinity": place.get("vicinity")
            }
            competitors.append(competitor)
            total_rating += place.get("rating", 0)
            total_reviews += place.get("user_ratings_total", 0)
        
        total_competitors = len(competitors)
        avg_rating = total_rating / total_competitors if total_competitors > 0 else 0
        
        competition_score = (total_competitors * 0.4) + (avg_rating * 20) + (total_reviews / 100)
        
        if total_competitors == 0:
            density_level = "No Competition"
        elif total_competitors <= 3:
            density_level = "Low Competition"
        elif total_competitors <= 7:
            density_level = "Medium Competition"
        elif total_competitors <= 15:
            density_level = "High Competition"
        else:
            density_level = "Very High Competition"
        
        return CompetitionResponse(
            competition_score=round(competition_score, 2),
            total_competitors=total_competitors,
            average_rating=round(avg_rating, 2),
            density_level=density_level,
            competitors=competitors
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))