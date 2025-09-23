"""
Polar JSON file parser

This module handles parsing of Polar JSON export files to extract run data
including GPS coordinates, heart rate, and other metrics for Strava upload.
"""

import json
import os
from datetime import datetime
from dateutil import parser
from typing import List, Dict, Any, Optional


class PolarJsonParser:
    """Parser for Polar JSON export files."""

    def __init__(self, data_dir: str = "polar_data", include_all_activities: bool = False):
        self.data_dir = data_dir
        self.include_all_activities = include_all_activities

    def parse_json_file(self, file_path: str) -> Optional[Dict[str, Any]]:
        """Parse a single Polar JSON file and extract run data."""
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            # Check if this is a training session
            if "exercises" not in data or not data["exercises"]:
                return None

            exercise = data["exercises"][0]

            # Filter activities based on include_all_activities flag
            sport = exercise.get("sport", "").upper()
            if not self.include_all_activities:
                # Only process running activities
                if sport not in ["ROAD_RUNNING", "TRAIL_RUNNING", "RUNNING"]:
                    return None
            # If include_all_activities is True, process all activities

            # Extract basic info
            start_time = parser.parse(data["startTime"])
            distance_meters = exercise.get("distance", 0)
            distance_km = distance_meters / 1000

            # Parse duration (ISO 8601 format like "PT1162.285S")
            duration_str = exercise.get("duration", "PT0S")
            duration_seconds = self._parse_duration(duration_str)

            # Extract heart rate data
            heart_rate = exercise.get("heartRate", {})
            avg_hr = heart_rate.get("avg", 0)
            max_hr = heart_rate.get("max", 0)

            # Extract GPS data if available
            gps_track = self._extract_gps_track(data)

            # Extract elevation and cadence data
            ascent = exercise.get("ascent", 0)
            descent = exercise.get("descent", 0)
            cadence_info = exercise.get("cadence", {})

            return {
                "date": start_time.date(),
                "start_time": start_time,
                "distance_km": distance_km,
                "duration_seconds": duration_seconds,
                "duration_minutes": duration_seconds / 60,
                "sport": sport,
                "avg_heart_rate": avg_hr,
                "max_heart_rate": max_hr,
                "gps_track": gps_track,
                "file_path": file_path,
                # Elevation and cadence data
                "ascent_meters": ascent,
                "descent_meters": descent,
                "avg_cadence": cadence_info.get("avg", 0),
                "max_cadence": cadence_info.get("max", 0),
            }

        except Exception as e:
            print(f"Error parsing {file_path}: {e}")
            return None

    def _parse_duration(self, duration_str: str) -> float:
        """Parse ISO 8601 duration string to seconds."""
        try:
            # Remove 'PT' prefix and 'S' suffix
            duration_str = duration_str.replace("PT", "").replace("S", "")
            return float(duration_str)
        except:
            return 0.0

    def _extract_gps_track(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract GPS track points from the data."""
        gps_track = []

        # Look for GPS data in samples
        exercises = data.get("exercises", [])
        if exercises:
            exercise = exercises[0]
            samples = exercise.get("samples", {})

            # Check for GPS track points
            if "gps-track" in samples:
                track_points = samples["gps-track"]
                for point in track_points:
                    gps_track.append(
                        {
                            "timestamp": point.get("timestamp"),
                            "latitude": point.get("latitude"),
                            "longitude": point.get("longitude"),
                            "altitude": point.get("altitude"),
                            "speed": point.get("speed"),
                            "heart_rate": point.get("heartRate"),
                        }
                    )
            elif "recordedRoute" in samples:
                # Alternative GPS data format - get GPS points
                track_points = samples["recordedRoute"]

                # Get heart rate and cadence data separately and create lookups
                heart_rate_data = samples.get("heartRate", [])
                cadence_data = samples.get("cadence", [])

                hr_dict = {}
                for hr_point in heart_rate_data:
                    timestamp = hr_point.get("dateTime")
                    if timestamp:
                        hr_dict[timestamp] = hr_point.get("value")

                # Create cadence lookup with closest timestamp matching
                cadence_dict = {}
                for cadence_point in cadence_data:
                    timestamp = cadence_point.get("dateTime")
                    value = cadence_point.get("value")
                    if timestamp and value is not None:
                        cadence_dict[timestamp] = value

                for point in track_points:
                    timestamp = point.get("dateTime")
                    heart_rate = hr_dict.get(timestamp) if timestamp else None

                    # Find closest cadence value if exact timestamp not found
                    cadence = cadence_dict.get(timestamp)
                    if cadence is None and timestamp:
                        cadence = self._find_closest_cadence(timestamp, cadence_dict)

                    gps_track.append(
                        {
                            "timestamp": timestamp,
                            "latitude": point.get("latitude"),
                            "longitude": point.get("longitude"),
                            "altitude": point.get("altitude"),
                            "speed": None,  # Not available in recordedRoute
                            "heart_rate": heart_rate,
                            "cadence": cadence,
                        }
                    )

        return gps_track

    def _find_closest_cadence(
        self, target_timestamp: str, cadence_dict: Dict[str, Any]
    ) -> Optional[Any]:
        """Find the closest cadence value for a given timestamp."""
        from datetime import datetime

        try:
            target_dt = datetime.fromisoformat(target_timestamp.replace("Z", "+00:00"))

            closest_timestamp = None
            min_diff = float("inf")

            for timestamp in cadence_dict.keys():
                try:
                    cadence_dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                    diff = abs((target_dt - cadence_dt).total_seconds())

                    if diff < min_diff:
                        min_diff = diff
                        closest_timestamp = timestamp
                except ValueError:
                    continue

            # Only return if within 5 seconds (reasonable tolerance)
            if closest_timestamp and min_diff <= 5.0:
                return cadence_dict[closest_timestamp]

        except ValueError:
            pass

        return None

    def load_polar_runs(self) -> List[Dict[str, Any]]:
        """Load all Polar runs from JSON files in the data directory."""
        runs = []

        # Walk through the data directory recursively
        for root, dirs, files in os.walk(self.data_dir):
            for file in files:
                if file.endswith(".json") and "training-session" in file:
                    file_path = os.path.join(root, file)
                    run_data = self.parse_json_file(file_path)
                    if run_data:
                        runs.append(run_data)

        # Sort by date
        runs.sort(key=lambda x: x["date"])

        return runs


def main():
    """Test the JSON parser."""
    parser = PolarJsonParser()
    runs = parser.load_polar_runs()

    print(f"Found {len(runs)} Polar runs:")
    for run in runs[:5]:  # Show first 5
        print(f"  {run['date']} - {run['distance_km']:.2f} km ({run['duration_minutes']:.1f} min)")


if __name__ == "__main__":
    main()
