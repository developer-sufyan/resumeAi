from app.schemas.job import SearchQuery
from app.tools.job_platforms.base import ManualJobAdapter

CITY_PAGES = {
    "faisalabad", "gujranwala", "islamabad", "karachi", "lahore", "multan",
    "peshawar", "quetta", "rawalpindi", "sialkot",
}


class MustakbilAdapter(ManualJobAdapter):
    name = "Mustakbil.com"
    reason = "Opens a city page where supported. Enter your keywords in Mustakbil's search."

    def link(self, query: SearchQuery) -> str:
        city = query.location.split(",", 1)[0].strip().casefold()
        base = "https://www.mustakbil.com/jobs/pakistan"
        return f"{base}/{city}" if city in CITY_PAGES else base
