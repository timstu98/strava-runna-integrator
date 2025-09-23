"""
Strava API Client

This module handles interactions with the Strava API to fetch running activities.
"""

import requests
from datetime import date, datetime
from typing import List, Dict, Optional, Any
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class StravaClient:
    """Client for interacting with the Strava API."""

    def __init__(self, access_token: str):
        self.access_token = access_token
        self.base_url = "https://www.strava.com/api/v3"
        self.headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        }

    def test_connection(self) -> bool:
        """Test if the API connection is working."""
        try:
            response = requests.get(f"{self.base_url}/athlete", headers=self.headers)
            if response.status_code == 200:
                athlete_data = response.json()
                logger.info(
                    f"Connected to Strava as: {athlete_data.get('firstname', 'Unknown')} {athlete_data.get('lastname', '')}"
                )
                return True
            else:
                logger.error(f"Failed to connect to Strava API: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"Error testing Strava connection: {e}")
            return False

    def get_running_activities(self, start_date: date, limit: int = 200) -> List[Dict]:
        """
        Get running activities from Strava starting from a given date.

        Args:
            start_date: Date to start fetching activities from
            limit: Maximum number of activities to fetch

        Returns:
            List of running activity dictionaries
        """
        try:
            # Convert date to Unix timestamp
            start_timestamp = int(datetime.combine(start_date, datetime.min.time()).timestamp())

            params = {"after": start_timestamp, "per_page": limit, "page": 1}

            activities = []
            page = 1

            while True:
                params["page"] = page
                response = requests.get(
                    f"{self.base_url}/athlete/activities", headers=self.headers, params=params
                )

                if response.status_code != 200:
                    logger.error(f"Failed to fetch activities: {response.status_code}")
                    break

                page_activities = response.json()

                # Filter for running activities only
                running_activities = [
                    activity for activity in page_activities if activity.get("type") == "Run"
                ]

                activities.extend(running_activities)

                # If we got fewer activities than requested, we've reached the end
                if len(page_activities) < limit:
                    break

                page += 1

                # Safety check to prevent infinite loops
                if page > 10:
                    logger.warning("Reached maximum page limit, stopping")
                    break

            logger.info(f"Fetched {len(activities)} running activities from Strava")
            return activities

        except Exception as e:
            logger.error(f"Error fetching Strava activities: {e}")
            return []

    def get_all_activities(self, start_date: date, limit: int = 200) -> List[Dict]:
        """
        Get all activities from Strava starting from a given date.

        Args:
            start_date: Date to start fetching activities from
            limit: Maximum number of activities to fetch

        Returns:
            List of all activity dictionaries
        """
        try:
            # Convert date to Unix timestamp
            start_timestamp = int(datetime.combine(start_date, datetime.min.time()).timestamp())

            params = {"after": start_timestamp, "per_page": limit, "page": 1}

            activities = []
            page = 1

            while True:
                params["page"] = page
                response = requests.get(
                    f"{self.base_url}/athlete/activities", headers=self.headers, params=params
                )

                if response.status_code != 200:
                    logger.error(f"Failed to fetch activities: {response.status_code}")
                    break

                page_activities = response.json()
                activities.extend(page_activities)

                # If we got fewer activities than requested, we've reached the end
                if len(page_activities) < limit:
                    break

                page += 1

                # Safety check to prevent infinite loops
                if page > 10:
                    logger.warning("Reached maximum page limit, stopping")
                    break

            logger.info(f"Fetched {len(activities)} total activities from Strava")
            return activities

        except Exception as e:
            logger.error(f"Error fetching Strava activities: {e}")
            return []

    def get_activity_by_id(self, activity_id: int) -> Optional[Dict]:
        """
        Get a specific activity by its ID.

        Args:
            activity_id: Strava activity ID

        Returns:
            Activity dictionary or None if not found
        """
        try:
            response = requests.get(
                f"{self.base_url}/activities/{activity_id}", headers=self.headers
            )

            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Failed to fetch activity {activity_id}: {response.status_code}")
                return None

        except Exception as e:
            logger.error(f"Error fetching activity {activity_id}: {e}")
            return None

    def upload_activity(
        self, file_path: str, activity_type: str = "run", name: str = None, description: str = None
    ) -> Optional[Dict]:
        """
        Upload an activity file to Strava.

        Args:
            file_path: Path to the activity file (.tcx, .gpx, etc.)
            activity_type: Type of activity (default: 'run')
            name: Optional name for the activity
            description: Optional description for the activity

        Returns:
            Upload response dictionary or None if failed
        """
        try:
            # Determine data type from file extension
            file_ext = Path(file_path).suffix.lower()
            if file_ext == ".tcx":
                data_type = "tcx"
            elif file_ext == ".gpx":
                data_type = "gpx"
            elif file_ext == ".fit":
                data_type = "fit"
            else:
                data_type = "tcx"  # Default to TCX

            # Prepare the upload data exactly like the working curl command
            upload_data = {
                "sport_type": activity_type,
                "name": f"Polar {activity_type} - {Path(file_path).stem}",
                "description": "Synced from Polar Flow via Polar Sync Tool",
                "trainer": "0",
                "commute": "0",
                "data_type": data_type,
                "external_id": Path(file_path).name,
                "file": (Path(file_path).name, open(file_path, "rb"), "application/octet-stream"),
            }

            # Debug: Print upload data
            print(f"Debug - Upload data: {list(upload_data.keys())}")
            print(f"Debug - Sport type: {activity_type}")
            print(f"Debug - Data type: {data_type}")
            print(f"Debug - File: {Path(file_path).name}")

            # Use curl command since it works reliably
            import subprocess
            import json

            curl_cmd = [
                "curl",
                "-X",
                "POST",
                "https://www.strava.com/api/v3/uploads",
                "-H",
                f"Authorization: Bearer {self.access_token}",
                "-F",
                f"sport_type={activity_type}",
                "-F",
                f"name=Polar {activity_type} - {Path(file_path).stem}",
                "-F",
                "description=Synced from Polar Flow via Polar Sync Tool",
                "-F",
                "trainer=0",
                "-F",
                "commute=0",
                "-F",
                f"data_type={data_type}",
                "-F",
                f"external_id={Path(file_path).name}",
                "-F",
                f"file=@{file_path}",
            ]

            try:
                result = subprocess.run(curl_cmd, capture_output=True, text=True, timeout=30)
                if result.returncode == 0:
                    response_data = json.loads(result.stdout)
                    response = type(
                        "Response", (), {"status_code": 201, "json": lambda self: response_data}
                    )()
                else:
                    response = type(
                        "Response",
                        (),
                        {"status_code": 500, "text": result.stderr or "Curl command failed"},
                    )()
            except Exception as e:
                response = type("Response", (), {"status_code": 500, "text": str(e)})()

            if response.status_code == 201:
                result = response.json()
                logger.info(f"Upload initiated: {result.get('id')}")
                print(f"✅ Upload successful! Upload ID: {result.get('id')}")

                # Check if upload is complete or needs processing
                if result.get("status") == "Your activity is still being processed.":
                    print("🔄 Upload is being processed by Strava...")
                    # Poll for completion
                    return self._poll_upload_status(result.get("id"))
                else:
                    return result
            elif response.status_code == 400:
                error_data = response.json()
                logger.error(f"Bad request: {error_data}")
                print(f"❌ Bad request: {error_data.get('error', 'Unknown error')}")
                return None
            else:
                logger.error(f"Failed to upload activity: {response.status_code} - {response.text}")
                print(f"❌ Upload failed: {response.status_code} - {response.text}")
                return None

        except Exception as e:
            logger.error(f"Error uploading activity: {e}")
            return None

    def _poll_upload_status(self, upload_id: int, max_attempts: int = 30) -> Optional[Dict]:
        """
        Poll the upload status until completion or timeout.

        Args:
            upload_id: The upload ID returned from the upload request
            max_attempts: Maximum number of polling attempts (default: 30 seconds)

        Returns:
            Activity data if successful, None if failed or timeout
        """
        import time

        for attempt in range(max_attempts):
            try:
                response = requests.get(
                    f"https://www.strava.com/api/v3/uploads/{upload_id}",
                    headers={"Authorization": f"Bearer {self.access_token}"},
                )

                if response.status_code == 200:
                    status_data = response.json()
                    status = status_data.get("status")

                    if status == "Your activity is ready.":
                        activity_id = status_data.get("activity_id")
                        if activity_id:
                            print(f"✅ Activity processed successfully! Activity ID: {activity_id}")
                            return {"id": activity_id, "status": "ready"}
                        else:
                            print("❌ Activity ready but no activity ID returned")
                            return None
                    elif status == "There was an error processing your activity.":
                        error_msg = status_data.get("error", "Unknown error")
                        print(f"❌ Activity processing failed: {error_msg}")
                        return None
                    elif status == "Your activity is still being processed.":
                        print(f"🔄 Still processing... (attempt {attempt + 1}/{max_attempts})")
                        time.sleep(1)  # Wait 1 second before next poll
                        continue
                    else:
                        print(f"❌ Unknown status: {status}")
                        return None
                else:
                    print(f"❌ Failed to check upload status: {response.status_code}")
                    return None

            except Exception as e:
                print(f"❌ Error checking upload status: {e}")
                return None

        print("❌ Upload processing timeout")
        return None

    def upload_activity_direct(self, activity_data: Dict) -> Optional[Dict]:
        """
        Upload an activity directly via API (without file upload).

        Args:
            activity_data: Dictionary containing activity data

        Returns:
            Upload response dictionary or None if failed
        """
        try:
            # Strava API expects form data, not JSON
            headers = {"Authorization": f"Bearer {self.access_token}"}

            response = requests.post(
                f"{self.base_url}/activities", headers=headers, data=activity_data
            )

            if response.status_code == 201:
                result = response.json()
                logger.info(f"Successfully uploaded activity: {result.get('id')}")
                return result
            else:
                logger.error(f"Failed to upload activity: {response.status_code} - {response.text}")
                return None

        except Exception as e:
            logger.error(f"Error uploading activity: {e}")
            return None

    def check_upload_status(self, upload_id: int) -> Optional[Dict]:
        """
        Check the status of an upload.

        Args:
            upload_id: Upload ID from upload_activity response

        Returns:
            Upload status dictionary or None if failed
        """
        try:
            response = requests.get(f"{self.base_url}/uploads/{upload_id}", headers=self.headers)

            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Failed to check upload status: {response.status_code}")
                return None

        except Exception as e:
            logger.error(f"Error checking upload status: {e}")
            return None

    def delete_activity(self, activity_id: int) -> bool:
        """
        Delete an activity from Strava.

        Args:
            activity_id: Strava activity ID

        Returns:
            True if successful, False otherwise
        """
        try:
            response = requests.delete(
                f"{self.base_url}/activities/{activity_id}", headers=self.headers
            )

            if response.status_code == 204:
                logger.info(f"Successfully deleted activity {activity_id}")
                return True
            else:
                logger.error(f"Failed to delete activity {activity_id}: {response.status_code}")
                return False

        except Exception as e:
            logger.error(f"Error deleting activity {activity_id}: {e}")
            return False

    def get_activity_rich_data(self, activity_id: int) -> Dict[str, Any]:
        """
        Get rich data (photos, comments, likes) for a specific activity.

        Args:
            activity_id: Strava activity ID

        Returns:
            Dictionary containing rich data information
        """
        try:
            # Get basic activity data
            activity = self.get_activity_by_id(activity_id)
            if not activity:
                return {"has_gps": False, "has_photos": False, "comment_count": 0, "like_count": 0}

            rich_data = {
                "has_gps": bool(activity.get("start_latlng") and activity.get("end_latlng")),
                "has_photos": bool(activity.get("photos", {}).get("primary")),
                "comment_count": activity.get("comment_count", 0),
                "like_count": activity.get("likes_count", 0),
                "kudos_count": activity.get("kudos_count", 0),
                "has_description": bool(activity.get("description", "").strip()),
                "has_gear": bool(activity.get("gear_id")),
                "has_splits": bool(activity.get("splits_metric")),
                "has_heart_rate": bool(activity.get("has_heartrate")),
                "has_power": bool(activity.get("has_kj")),
                "elevation_gain": activity.get("total_elevation_gain", 0),
                "max_speed": activity.get("max_speed", 0),
                "average_speed": activity.get("average_speed", 0),
            }

            return rich_data

        except Exception as e:
            logger.error(f"Error getting rich data for activity {activity_id}: {e}")
            return {"has_gps": False, "has_photos": False, "comment_count": 0, "like_count": 0}
