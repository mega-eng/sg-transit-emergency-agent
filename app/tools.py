"""Singapore transport tools for the emergency_responder ADK agent (simulated live data)."""
import json

_SCHEDULES = {
    "Jurong East": {"code": "EW24/NS1", "lines": ["East-West Line", "North-South Line"],
                    "next_trains": {"EW towards Pasir Ris": ["Delayed", "Delayed"],
                                    "NS towards Marina South Pier": ["3 min", "8 min"]}},
    "Clementi": {"code": "EW23", "lines": ["East-West Line"],
                 "next_trains": {"EW towards Pasir Ris": ["Suspended"],
                                 "EW towards Tuas Link": ["Suspended"]}},
    "Buona Vista": {"code": "EW21/CC22", "lines": ["East-West Line", "Circle Line"],
                    "next_trains": {"EW towards Pasir Ris": ["4 min", "10 min"],
                                    "CC towards HarbourFront": ["2 min", "7 min"]}},
}


def get_mrt_schedule(station: str) -> str:
    """Get the next MRT train arrivals for a Singapore MRT station.

    Args:
        station: Station name, e.g. "Jurong East", "Clementi" or "Buona Vista".

    Returns:
        JSON string with the station code, lines served and next train arrivals.
    """
    for name, data in _SCHEDULES.items():
        if name.lower() == station.strip().lower():
            return json.dumps({"status": "success", "station": name, **data})
    return json.dumps({"status": "error", "message": f"No schedule data for '{station}'.",
                       "known_stations": list(_SCHEDULES)})


def get_live_incidents() -> str:
    """Get current live MRT service disruptions in Singapore.

    Returns:
        JSON string listing active incidents with line, affected segment, cause and advice.
    """
    return json.dumps({"status": "success", "incidents": [{
        "line": "East-West Line (EWL)",
        "segment": "Jurong East (EW24) <-> Clementi (EW23)",
        "cause": "Track signalling fault",
        "impact": "No train service between Jurong East and Clementi in both directions",
        "estimated_recovery": "60-90 minutes",
        "advice": "Free bridging buses at designated stops; use NSL and Circle Line alternatives.",
    }]})


def compute_alternative_route(origin: str, destination: str) -> str:
    """Compute an alternative route around the current EWL disruption.

    Args:
        origin: Starting station, e.g. "Jurong East".
        destination: Destination station, e.g. "Buona Vista".

    Returns:
        JSON string with recommended and backup routes, steps and estimated travel times.
    """
    o, d = origin.strip().lower(), destination.strip().lower()
    if o == "jurong east" and d == "buona vista":
        return json.dumps({"status": "success", "origin": "Jurong East", "destination": "Buona Vista",
            "recommended": {"mode": "Free bridging bus + MRT", "estimated_minutes": 30, "steps": [
                "Board the free bridging bus at Jurong East Bus Interchange to Clementi",
                "At Clementi take the East-West Line towards Pasir Ris (service resumes east of Clementi)",
                "Alight at Buona Vista (EW21)"]},
            "backup": {"mode": "MRT via North-South and Circle Line", "estimated_minutes": 45, "steps": [
                "Take the North-South Line from Jurong East (NS1) to Bishan (NS17)",
                "Transfer to the Circle Line towards HarbourFront",
                "Alight at Buona Vista (CC22)"]}})
    return json.dumps({"status": "success", "origin": origin, "destination": destination,
        "recommended": {"mode": "Bus / taxi", "estimated_minutes": None,
                        "steps": ["Use free bridging buses around the EWL fault, then continue by MRT."]}})


def calculate_commute_delay_and_fare(distance_km: float, bus_delay_mins: int) -> str:
    """Calculate the commuter's fare and refund eligibility for a disrupted journey.

    Args:
        distance_km: Journey distance in kilometres.
        bus_delay_mins: Delay in minutes caused by the disruption (bridging bus wait and travel).

    Returns:
        JSON string with the base fare, refund amount and net fare in SGD.
    """
    base_fare = round(1.09 + max(distance_km - 3.2, 0) * 0.10, 2)
    if bus_delay_mins >= 30:
        refund = base_fare
    elif bus_delay_mins >= 15:
        refund = round(base_fare * 0.5, 2)
    else:
        refund = 0.0
    return json.dumps({"status": "success", "distance_km": distance_km, "delay_mins": bus_delay_mins,
                       "base_fare_sgd": base_fare, "refund_sgd": refund,
                       "net_fare_sgd": round(base_fare - refund, 2),
                       "policy": "Full refund for delays of 30+ min, 50% for 15-29 min."})
