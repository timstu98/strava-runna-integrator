"""
TCX File Generator

This module generates TCX files from Polar JSON data to preserve GPS tracks,
heart rate data, and other metrics for Strava upload.
"""

import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any, Optional
import os


class TCXGenerator:
    """Generates TCX files from Polar activity data."""

    def __init__(self):
        self.namespace = "http://www.garmin.com/xmlschemas/TrainingCenterDatabase/v2"
        self.activity_namespace = "http://www.garmin.com/xmlschemas/ActivityExtension/v2"

    def create_tcx_file(self, activity_data: Dict[str, Any], output_path: str) -> bool:
        """
        Create a TCX file from Polar activity data.

        Args:
            activity_data: Dictionary containing activity data from PolarJsonParser
            output_path: Path where to save the TCX file

        Returns:
            True if successful, False otherwise
        """
        try:
            # Create root element
            root = ET.Element("TrainingCenterDatabase")
            root.set("xmlns", self.namespace)
            root.set("xmlns:xsi", "http://www.w3.org/2001/XMLSchema-instance")
            root.set(
                "xsi:schemaLocation",
                f"{self.namespace} http://www.garmin.com/xmlschemas/TrainingCenterDatabase/v2.xsd",
            )

            # Create activities element
            activities = ET.SubElement(root, "Activities")

            # Create activity element
            activity = ET.SubElement(activities, "Activity")
            activity.set("Sport", self._map_sport_type(activity_data.get("sport", "Running")))

            # Add activity ID and name
            activity_id = ET.SubElement(activity, "Id")
            activity_id.text = activity_data["start_time"].isoformat()

            # Create lap
            lap = ET.SubElement(activity, "Lap")
            lap.set("StartTime", activity_data["start_time"].isoformat())

            # Add total time
            total_time = ET.SubElement(lap, "TotalTimeSeconds")
            total_time.text = str(activity_data["duration_seconds"])

            # Add distance
            distance = ET.SubElement(lap, "DistanceMeters")
            distance.text = str(activity_data["distance_km"] * 1000)

            # Add calories (estimate if not available)
            calories = ET.SubElement(lap, "Calories")
            calories.text = str(self._estimate_calories(activity_data))

            # Add average heart rate if available (must come before Intensity)
            if activity_data.get("avg_heart_rate", 0) > 0:
                avg_hr = ET.SubElement(lap, "AverageHeartRateBpm")
                avg_hr_value = ET.SubElement(avg_hr, "Value")
                avg_hr_value.text = str(activity_data["avg_heart_rate"])

            # Add maximum heart rate if available (must come before Intensity)
            if activity_data.get("max_heart_rate", 0) > 0:
                max_hr = ET.SubElement(lap, "MaximumHeartRateBpm")
                max_hr_value = ET.SubElement(max_hr, "Value")
                max_hr_value.text = str(activity_data["max_heart_rate"])

            # Add intensity
            intensity = ET.SubElement(lap, "Intensity")
            intensity.text = "Active"

            # Add cadence if available (must come after Intensity)
            if activity_data.get("avg_cadence", 0) > 0:
                cadence = ET.SubElement(lap, "Cadence")
                cadence.text = str(int(activity_data["avg_cadence"]))

            # Add trigger method
            trigger_method = ET.SubElement(lap, "TriggerMethod")
            trigger_method.text = "Manual"

            # Add track points
            track = ET.SubElement(lap, "Track")
            gps_track = activity_data.get("gps_track", [])

            if gps_track:
                for point in gps_track:
                    track_point = self._create_track_point(point, activity_data["start_time"])
                    track.append(track_point)
            else:
                # If no GPS data, create a simple track point
                track_point = self._create_simple_track_point(activity_data)
                track.append(track_point)

            # Add creator info
            creator = ET.SubElement(activity, "Creator")
            creator.set("xsi:type", "Device_t")
            name = ET.SubElement(creator, "Name")
            name.text = "Polar Sync Tool"
            unit_id = ET.SubElement(creator, "UnitId")
            unit_id.text = "0"
            product_id = ET.SubElement(creator, "ProductID")
            product_id.text = "0"
            version = ET.SubElement(creator, "Version")
            version_major = ET.SubElement(version, "VersionMajor")
            version_major.text = "1"
            version_minor = ET.SubElement(version, "VersionMinor")
            version_minor.text = "0"

            # Create the tree and write to file
            tree = ET.ElementTree(root)
            ET.indent(tree, space="  ", level=0)
            tree.write(output_path, encoding="utf-8", xml_declaration=True)

            return True

        except Exception as e:
            print(f"Error creating TCX file: {e}")
            return False

    def _map_sport_type(self, polar_sport: str) -> str:
        """Map Polar sport type to TCX sport type."""
        sport_mapping = {
            "ROAD_RUNNING": "Running",
            "TRAIL_RUNNING": "Running",
            "RUNNING": "Running",
            "CYCLING": "Biking",
            "INDOOR_CYCLING": "Biking",
            "SWIMMING": "Other",
            "WALKING": "Other",
            "HIKING": "Other",
        }
        return sport_mapping.get(polar_sport.upper(), "Other")

    def _estimate_calories(self, activity_data: Dict[str, Any]) -> int:
        """Estimate calories burned based on activity data."""
        # Simple estimation: ~100 calories per km for running
        distance_km = activity_data["distance_km"]
        duration_hours = activity_data["duration_seconds"] / 3600

        # Base calories per km
        base_calories = distance_km * 100

        # Adjust for duration (longer activities burn more per km)
        duration_factor = min(1.2, 1 + (duration_hours - 0.5) * 0.1)

        return int(base_calories * duration_factor)

    def _create_track_point(self, point: Dict[str, Any], start_time: datetime) -> ET.Element:
        """Create a track point element from GPS data."""
        track_point = ET.Element("Trackpoint")

        # Add time
        time_elem = ET.SubElement(track_point, "Time")
        if point.get("timestamp"):
            # Parse timestamp string to datetime
            try:
                if isinstance(point["timestamp"], str):
                    point_time = datetime.fromisoformat(point["timestamp"].replace("Z", "+00:00"))
                else:
                    # If it's a number, treat as seconds from start
                    point_time = start_time + timedelta(seconds=float(point["timestamp"]))
                time_elem.text = point_time.isoformat()
            except (ValueError, TypeError):
                # Fallback to start time if parsing fails
                time_elem.text = start_time.isoformat()
        else:
            time_elem.text = start_time.isoformat()

        # Add position if GPS data available
        if point.get("latitude") and point.get("longitude"):
            position = ET.SubElement(track_point, "Position")
            lat = ET.SubElement(position, "LatitudeDegrees")
            lat.text = str(point["latitude"])
            lon = ET.SubElement(position, "LongitudeDegrees")
            lon.text = str(point["longitude"])

            # Add altitude if available
            if point.get("altitude") is not None:
                altitude = ET.SubElement(track_point, "AltitudeMeters")
                altitude.text = str(point["altitude"])

        # Add heart rate if available
        heart_rate_value = point.get("heart_rate")
        if heart_rate_value is not None and heart_rate_value > 0:
            heart_rate = ET.SubElement(track_point, "HeartRateBpm")
            value = ET.SubElement(heart_rate, "Value")
            value.text = str(heart_rate_value)

        # Add cadence if available
        cadence_value = point.get("cadence")
        if cadence_value is not None and cadence_value > 0:
            cadence = ET.SubElement(track_point, "Cadence")
            cadence.text = str(int(cadence_value))

        return track_point

    def _create_simple_track_point(self, activity_data: Dict[str, Any]) -> ET.Element:
        """Create a simple track point when no GPS data is available."""
        track_point = ET.Element("Trackpoint")

        # Add time
        time_elem = ET.SubElement(track_point, "Time")
        time_elem.text = activity_data["start_time"].isoformat()

        # Add heart rate if available
        if activity_data.get("avg_heart_rate", 0) > 0:
            heart_rate = ET.SubElement(track_point, "HeartRateBpm")
            heart_rate.set("xsi:type", "HeartRateInBeatsPerMinute_t")
            value = ET.SubElement(heart_rate, "Value")
            value.text = str(activity_data["avg_heart_rate"])

        return track_point


def main():
    """Test the TCX generator."""
    # This would be used for testing
    pass


if __name__ == "__main__":
    main()
