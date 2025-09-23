#!/usr/bin/env python3
"""
Strava Test Upload Script

This script allows you to safely test uploading a single activity to Strava
for verification before running the full sync tool.
"""

import os
import json
import click
from datetime import datetime, timedelta
from pathlib import Path

from strava_client import StravaClient
from strava_auth import StravaAuthManager
from polar_json_parser import PolarJsonParser
from tcx_generator import TCXGenerator
from config import load_environment, STRAVA_TOKEN_ENV_VAR, KM_TO_MILES


def create_test_activity():
    """Create a simple test activity for upload."""
    # Create a test activity from yesterday with unique timestamp
    yesterday = datetime.now() - timedelta(days=1)
    import random

    random_minutes = random.randint(0, 59)
    test_time = yesterday.replace(hour=10, minute=random_minutes, second=0, microsecond=0)

    test_activity = {
        "name": f"Test Upload - Polar Sync Tool {test_time.strftime('%H%M')}",
        "type": "Run",
        "start_date_local": test_time.isoformat(),
        "elapsed_time": 1800,  # 30 minutes
        "distance": 5000,  # 5km in meters
        "description": f"Test upload from Polar sync tool - safe to delete (created {test_time.strftime('%Y-%m-%d %H:%M')})",
        "trainer": False,
        "commute": False,
        "private": True,  # Make it private for testing
    }

    return test_activity


def create_test_polar_data():
    """Create test Polar data for TCX/GPX generation."""
    yesterday = datetime.now() - timedelta(days=1)
    import random

    random_minutes = random.randint(0, 59)
    test_time = yesterday.replace(hour=10, minute=random_minutes, second=0, microsecond=0)

    # Create some sample GPS track points
    gps_track = []
    for i in range(10):  # 10 track points
        gps_track.append(
            {
                "timestamp": i * 180,  # Every 3 minutes
                "latitude": 37.7749 + (i * 0.001),  # Move north slightly
                "longitude": -122.4194 + (i * 0.001),  # Move east slightly
                "altitude": 100 + (i * 5),  # Gradually increase altitude
                "speed": 3.0 + (i * 0.1),  # Gradually increase speed
                "heart_rate": 140 + (i * 2),  # Gradually increase HR
            }
        )

    return {
        "start_time": test_time,
        "duration_seconds": 1800,  # 30 minutes
        "distance_km": 5.0,
        "sport": "ROAD_RUNNING",
        "avg_heart_rate": 150,
        "max_heart_rate": 170,
        "gps_track": gps_track,
    }


def create_tcx_test_file():
    """Create a TCX test file."""
    try:
        tcx_generator = TCXGenerator()
        polar_data = create_test_polar_data()

        # Create temp directory
        temp_dir = Path("temp_test_uploads")
        temp_dir.mkdir(exist_ok=True)

        # Generate TCX file
        tcx_filename = f"test_upload_{polar_data['start_time'].strftime('%Y%m%d_%H%M%S')}.tcx"
        tcx_path = temp_dir / tcx_filename

        success = tcx_generator.create_tcx_file(polar_data, str(tcx_path))
        if success:
            return str(tcx_path)
        else:
            return None

    except Exception as e:
        print(f"❌ Error creating TCX file: {e}")
        return None


def create_gpx_test_file():
    """Create a GPX test file."""
    try:
        import xml.etree.ElementTree as ET

        polar_data = create_test_polar_data()

        # Create temp directory
        temp_dir = Path("temp_test_uploads")
        temp_dir.mkdir(exist_ok=True)

        # Create GPX root
        root = ET.Element("gpx")
        root.set("version", "1.1")
        root.set("creator", "Polar Sync Tool Test")
        root.set("xmlns", "http://www.topografix.com/GPX/1/1")
        root.set("xmlns:xsi", "http://www.w3.org/2001/XMLSchema-instance")
        root.set(
            "xsi:schemaLocation",
            "http://www.topografix.com/GPX/1/1 http://www.topografix.com/GPX/1/1/gpx.xsd",
        )

        # Add metadata
        metadata = ET.SubElement(root, "metadata")
        name = ET.SubElement(metadata, "name")
        name.text = f"Test Upload - Polar Sync Tool {polar_data['start_time'].strftime('%H%M')}"
        time_elem = ET.SubElement(metadata, "time")
        time_elem.text = polar_data["start_time"].isoformat()

        # Add track
        trk = ET.SubElement(root, "trk")
        trk_name = ET.SubElement(trk, "name")
        trk_name.text = f"Test Run {polar_data['start_time'].strftime('%Y-%m-%d')}"
        trk_type = ET.SubElement(trk, "type")
        trk_type.text = "running"

        # Add track segment
        trkseg = ET.SubElement(trk, "trkseg")

        # Add track points
        for point in polar_data["gps_track"]:
            trkpt = ET.SubElement(trkseg, "trkpt")
            trkpt.set("lat", str(point["latitude"]))
            trkpt.set("lon", str(point["longitude"]))

            if point.get("altitude"):
                ele = ET.SubElement(trkpt, "ele")
                ele.text = str(point["altitude"])

            time_elem = ET.SubElement(trkpt, "time")
            point_time = polar_data["start_time"] + timedelta(seconds=point["timestamp"])
            time_elem.text = point_time.isoformat()

            if point.get("heart_rate"):
                extensions = ET.SubElement(trkpt, "extensions")
                tpx = ET.SubElement(extensions, "ns3:TrackPointExtension")
                tpx.set("xmlns:ns3", "http://www.garmin.com/xmlschemas/TrackPointExtension/v1")
                hr = ET.SubElement(tpx, "ns3:hr")
                hr.text = str(point["heart_rate"])

        # Write file
        tree = ET.ElementTree(root)
        ET.indent(tree, space="  ", level=0)

        gpx_filename = f"test_upload_{polar_data['start_time'].strftime('%Y%m%d_%H%M%S')}.gpx"
        gpx_path = temp_dir / gpx_filename
        tree.write(gpx_path, encoding="utf-8", xml_declaration=True)

        return str(gpx_path)

    except Exception as e:
        print(f"❌ Error creating GPX file: {e}")
        return None


def upload_test_activity(strava_client: StravaClient, test_activity: dict):
    """Upload a test activity to Strava."""
    try:
        print("🔄 Uploading test activity to Strava...")
        print(f"   Name: {test_activity['name']}")
        print(f"   Date: {test_activity['start_date_local']}")
        print(f"   Distance: {test_activity['distance']/1000:.2f} km")
        print(f"   Duration: {test_activity['elapsed_time']/60:.1f} minutes")
        print(f"   Private: {test_activity['private']}")

        response = strava_client.upload_activity_direct(test_activity)

        if response:
            print(f"\n✅ Test activity uploaded successfully!")
            print(f"   Activity ID: {response.get('id', 'Unknown')}")
            print(f"   View on Strava: https://www.strava.com/activities/{response.get('id', '')}")
            return response
        else:
            print("❌ Failed to upload test activity")
            return None

    except Exception as e:
        print(f"❌ Error uploading test activity: {e}")
        return None


def upload_tcx_file(strava_client: StravaClient, file_path: str):
    """Upload a TCX file to Strava."""
    try:
        print("🔄 Uploading TCX file to Strava...")
        print(f"   File: {file_path}")

        result = strava_client.upload_activity(
            file_path=file_path,
            activity_type="run",
            name="Test TCX Upload - Polar Sync Tool",
            description="Test TCX upload from Polar sync tool - safe to delete",
        )

        if result:
            print(f"\n✅ TCX file uploaded successfully!")
            print(f"   Activity ID: {result.get('id', 'Unknown')}")
            print(f"   View on Strava: https://www.strava.com/activities/{result.get('id', '')}")
            return result
        else:
            print("❌ Failed to upload TCX file")
            return None

    except Exception as e:
        print(f"❌ Error uploading TCX file: {e}")
        return None


def upload_gpx_file(strava_client: StravaClient, file_path: str):
    """Upload a GPX file to Strava."""
    try:
        print("🔄 Uploading GPX file to Strava...")
        print(f"   File: {file_path}")

        result = strava_client.upload_activity(
            file_path=file_path,
            activity_type="run",
            name="Test GPX Upload - Polar Sync Tool",
            description="Test GPX upload from Polar sync tool - safe to delete",
        )

        if result:
            print(f"\n✅ GPX file uploaded successfully!")
            print(f"   Activity ID: {result.get('id', 'Unknown')}")
            print(f"   View on Strava: https://www.strava.com/activities/{result.get('id', '')}")
            return result
        else:
            print("❌ Failed to upload GPX file")
            return None

    except Exception as e:
        print(f"❌ Error uploading GPX file: {e}")
        return None


def delete_test_activity(strava_client: StravaClient, activity_id: int):
    """Delete a test activity from Strava."""
    try:
        print(f"🗑️  Deleting test activity {activity_id}...")

        # Get a fresh token for the delete operation
        try:
            auth_manager = StravaAuthManager()
            fresh_token = auth_manager.get_access_token()
            if fresh_token:
                # Create a new client with the fresh token
                fresh_client = StravaClient(fresh_token)
                success = fresh_client.delete_activity(activity_id)
            else:
                print("❌ Could not get fresh token for delete operation")
                success = False
        except Exception as e:
            print(f"❌ Error getting fresh token: {e}")
            # Fall back to original client
            success = strava_client.delete_activity(activity_id)

        if success:
            print("✅ Test activity deleted successfully!")
        else:
            print("❌ Failed to delete test activity")

        return success

    except Exception as e:
        print(f"❌ Error deleting test activity: {e}")
        return False


@click.command()
@click.option("--upload", is_flag=True, help="Upload a test activity (direct API)")
@click.option("--upload-tcx", is_flag=True, help="Upload a test TCX file")
@click.option("--upload-gpx", is_flag=True, help="Upload a test GPX file")
@click.option("--delete", type=int, help="Delete a test activity by ID")
@click.option("--list", "list_activities", is_flag=True, help="List recent activities")
@click.option(
    "--dry-run", is_flag=True, help="Show what would be uploaded without actually uploading"
)
def main(upload, upload_tcx, upload_gpx, delete, list_activities, dry_run):
    """Test Strava upload functionality safely."""

    # Load environment variables
    load_environment()

    # Try automated token management first
    try:
        auth_manager = StravaAuthManager()
        strava_token = auth_manager.get_access_token()
        if not strava_token:
            print("❌ Error: Could not obtain valid Strava token.")
            print("Please run: python setup_strava_auth.py --client-secret YOUR_SECRET")
            return
        print("✅ Using automated token management")
    except ValueError:
        # Fall back to manual token management
        strava_token = os.getenv(STRAVA_TOKEN_ENV_VAR)
        if not strava_token:
            print(f"❌ Error: Strava token is required.")
            print("Either set {STRAVA_TOKEN_ENV_VAR} in .env file or run:")
            print("python setup_strava_auth.py --client-secret YOUR_SECRET")
            return
        print("✅ Using manual token management")

    # Initialize Strava client
    strava_client = StravaClient(strava_token)

    # Test connection
    if not strava_client.test_connection():
        print("❌ Error: Failed to connect to Strava API. Please check your token.")
        return

    print("✅ Connected to Strava API successfully!")

    if list_activities:
        print("\n📋 Recent Activities:")
        print("-" * 30)

        # Get recent activities
        activities = strava_client.get_running_activities(datetime.now().date() - timedelta(days=7))

        for i, activity in enumerate(activities[:10]):  # Show last 10
            activity_date = activity.get("start_date", "Unknown")
            activity_name = activity.get("name", "Unknown")
            activity_id = activity.get("id", "Unknown")
            distance = activity.get("distance", 0) / 1000  # Convert to km

            print(f"{i+1:2d}. {activity_date[:10]} - {activity_name}")
            print(f"     ID: {activity_id}, Distance: {distance:.2f} km")

        return

    if delete:
        delete_test_activity(strava_client, delete)
        return

    if upload or upload_tcx or upload_gpx or dry_run:
        if dry_run:
            print("🔍 DRY RUN - Test activities that would be uploaded:")
            print("=" * 50)

            # Show direct API upload
            test_activity = create_test_activity()
            print("Direct API Upload:")
            print(json.dumps(test_activity, indent=2))
            print()

            # Show TCX file info
            print("TCX File Upload:")
            polar_data = create_test_polar_data()
            print(f"  GPS Track Points: {len(polar_data['gps_track'])}")
            print(f"  Distance: {polar_data['distance_km']} km")
            print(f"  Duration: {polar_data['duration_seconds']/60:.1f} min")
            print(
                f"  Heart Rate: {polar_data['avg_heart_rate']} avg, {polar_data['max_heart_rate']} max"
            )
            print()

            # Show GPX file info
            print("GPX File Upload:")
            print(f"  GPS Track Points: {len(polar_data['gps_track'])}")
            print(f"  Distance: {polar_data['distance_km']} km")
            print(f"  Duration: {polar_data['duration_seconds']/60:.1f} min")
            print(
                f"  Heart Rate: {polar_data['avg_heart_rate']} avg, {polar_data['max_heart_rate']} max"
            )
            print()

            print("💡 Run without --dry-run to actually upload these activities")
            return

        # Handle different upload types
        if upload:
            # Direct API upload
            test_activity = create_test_activity()
            result = upload_test_activity(strava_client, test_activity)
            if result:
                activity_id = result.get("id")
                print(f"\n📝 Next steps:")
                print(
                    f"1. Check the activity on Strava: https://www.strava.com/activities/{activity_id}"
                )
                print(f"2. Verify the data looks correct")
                print(f"3. Delete it with: python test_strava_upload.py --delete {activity_id}")
                print(f"4. Or delete it manually on Strava")
            else:
                print("\n❌ Upload failed. Check the error messages above.")

        elif upload_tcx:
            # TCX file upload
            tcx_path = create_tcx_test_file()
            if tcx_path:
                result = upload_tcx_file(strava_client, tcx_path)
                if result:
                    activity_id = result.get("id")
                    print(f"\n📝 Next steps:")
                    print(
                        f"1. Check the activity on Strava: https://www.strava.com/activities/{activity_id}"
                    )
                    print(f"2. Verify the GPS track and data looks correct")
                    print(f"3. Delete it with: python test_strava_upload.py --delete {activity_id}")
                    print(f"4. Or delete it manually on Strava")
                else:
                    print("\n❌ TCX upload failed. Check the error messages above.")
                # Clean up temp file
                Path(tcx_path).unlink(missing_ok=True)
            else:
                print("\n❌ Failed to create TCX file")

        elif upload_gpx:
            # GPX file upload
            gpx_path = create_gpx_test_file()
            if gpx_path:
                result = upload_gpx_file(strava_client, gpx_path)
                if result:
                    activity_id = result.get("id")
                    print(f"\n📝 Next steps:")
                    print(
                        f"1. Check the activity on Strava: https://www.strava.com/activities/{activity_id}"
                    )
                    print(f"2. Verify the GPS track and data looks correct")
                    print(f"3. Delete it with: python test_strava_upload.py --delete {activity_id}")
                    print(f"4. Or delete it manually on Strava")
                else:
                    print("\n❌ GPX upload failed. Check the error messages above.")
                # Clean up temp file
                Path(gpx_path).unlink(missing_ok=True)
            else:
                print("\n❌ Failed to create GPX file")


if __name__ == "__main__":
    main()
