#!/usr/bin/env python3
"""
Strava-Polar Run Comparison Tool with Automatic Token Management

This tool automatically handles Strava token refresh and OAuth flow.
"""

import os
import sys
import json
import logging
from datetime import datetime, date
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import click
import requests
from dateutil import parser as date_parser

from polar_json_parser import PolarJsonParser
from strava_client import StravaClient
from strava_auth import StravaAuthManager
from logger import setup_logger, ConsoleAndFileLogger
from config import (
    DEFAULT_TOLERANCE_KM,
    STRAVA_TOKEN_ENV_VAR,
    STATUS_MATCH,
    STATUS_MISMATCH,
    STATUS_MISSING_POLAR,
    STATUS_MISSING_STRAVA,
    ACTION_UPLOAD,
    ACTION_DUMP,
    ACTION_SKIP,
    Colors,
    load_environment,
)


class AutoRunComparator:
    """Main class to handle comparison with automatic token management."""

    def __init__(
        self,
        polar_dir: str,
        tolerance_km: float = 0.5,
        dry_run: bool = False,
        include_all_activities: bool = False,
    ):
        self.polar_dir = polar_dir
        self.tolerance_km = tolerance_km
        self.dry_run = dry_run
        self.include_all_activities = include_all_activities
        self.logger = setup_logger()
        self.dry_run_logs_dir = Path("dry_run_logs")
        if self.dry_run:
            self.dry_run_logs_dir.mkdir(exist_ok=True)

        # Initialize auth manager
        try:
            self.auth_manager = StravaAuthManager()
            self.strava_client = None  # Will be initialized when needed
        except ValueError as e:
            print(f"❌ {e}")
            print("Please set STRAVA_CLIENT_SECRET environment variable or run:")
            print("python strava_auth.py --authorize")
            sys.exit(1)

    def get_strava_client(self) -> StravaClient:
        """Get Strava client with automatic token refresh."""
        if self.strava_client is None:
            token = self.auth_manager.get_access_token()
            if not token:
                print("❌ Could not obtain valid Strava token. Please run:")
                print("python strava_auth.py --authorize")
                sys.exit(1)

            self.strava_client = StravaClient(token)

        return self.strava_client

    def calculate_dynamic_tolerance(self, distance_km: float) -> float:
        """Calculate dynamic tolerance based on distance."""
        tolerance_km = max(0.5, distance_km * 0.05)
        return tolerance_km

    def load_polar_runs(self) -> Dict[date, List[Dict]]:
        """Load and parse all Polar JSON files."""
        polar_runs = {}

        try:
            polar_parser = PolarJsonParser(include_all_activities=self.include_all_activities)
            runs = polar_parser.load_polar_runs()

            for run in runs:
                run_date = run["date"]
                if run_date not in polar_runs:
                    polar_runs[run_date] = []
                polar_runs[run_date].append(run)

        except Exception as e:
            self.logger.error(f"Error loading Polar runs: {e}")

        return polar_runs

    def load_strava_runs(
        self, start_date: date, include_all_activities: bool = False
    ) -> Dict[date, List[Dict]]:
        """Load runs from Strava API starting from the given date."""
        if self.dry_run:
            print("   🔍 DRY RUN: Fetching real Strava data (no uploads will be performed)")

        try:
            strava_client = self.get_strava_client()

            if include_all_activities:
                activities = strava_client.get_all_activities(start_date)
            else:
                activities = strava_client.get_running_activities(start_date)

            strava_runs = {}

            for activity in activities:
                activity_date = date_parser.parse(activity["start_date"]).date()
                if activity_date not in strava_runs:
                    strava_runs[activity_date] = []
                strava_runs[activity_date].append(activity)

            return strava_runs
        except Exception as e:
            self.logger.error(f"Error loading Strava runs: {e}")
            return {}

    def compare_runs(
        self, polar_runs: List[Dict], strava_runs: List[Dict]
    ) -> Tuple[bool, float, float]:
        """Compare Polar and Strava activities for a given day."""
        if not polar_runs or not strava_runs:
            return False, 0.0, 0.0

        polar_activity = polar_runs[0]
        strava_activity = strava_runs[0]

        # Check if activity types match (if we're comparing all activities)
        if self.include_all_activities:
            polar_sport = polar_activity.get("sport", "").upper()
            strava_sport = strava_activity.get("type", "").upper()

            # Map Polar sports to Strava types
            sport_mapping = {
                "ROAD_RUNNING": "Run",
                "RUNNING": "Run",
                "TRAIL_RUNNING": "Run",
                "CYCLING": "Ride",
                "ROAD_CYCLING": "Ride",
                "MOUNTAIN_BIKING": "MountainBikeRide",
                "SWIMMING": "Swim",
                "POOL_SWIMMING": "Swim",
                "STRENGTH_TRAINING": "WeightTraining",
                "WEIGHTLIFTING": "WeightTraining",
                "WALKING": "Walk",
                "HIKING": "Hike",
                "SKIING": "AlpineSki",
                "DOWNHILL_SKIING": "AlpineSki",
                "GOLF": "Golf",
                "TENNIS": "Tennis",
                "ROWING": "Rowing",
                "ELLIPTICAL": "Elliptical",
                "YOGA": "Yoga",
                "PILATES": "Pilates",
            }

            expected_strava_type = sport_mapping.get(polar_sport, polar_sport)
            if strava_sport != expected_strava_type:
                return False, 0.0, 0.0

        polar_distance_km = polar_activity["distance_km"]
        strava_distance_meters = strava_activity["distance"]
        strava_distance_km = strava_distance_meters / 1000

        avg_distance_km = (polar_distance_km + strava_distance_km) / 2
        tolerance_km = self.calculate_dynamic_tolerance(avg_distance_km)

        difference_km = abs(polar_distance_km - strava_distance_km)
        is_match = difference_km <= tolerance_km

        return is_match, difference_km, tolerance_km

    def format_run_info(
        self, runs: List[Dict], source: str, rich_data_list: List[Dict] = None
    ) -> str:
        """Format activity information for display with GPS and description indicators."""
        if not runs:
            activity_type = "activities" if self.include_all_activities else "runs"
            return f"No {source} {activity_type}"

        info = []
        for i, run in enumerate(runs):
            if source == "Polar":
                time_str = run["start_time"].strftime("%H:%M")
                distance_km = run["distance_km"]
                distance_str = f"{distance_km:.2f} km"
                duration_str = f"{run['duration_minutes']:.1f} min"
                sport_type = run.get("sport", "Unknown")

                # Check for GPS data
                gps_indicator = "🗺️" if run.get("gps_track") else "📍"

                info.append(
                    f"  {i+1}. {time_str} - {distance_str} ({duration_str}) [{sport_type}] {gps_indicator}"
                )
            else:  # Strava
                time_str = date_parser.parse(run["start_date"]).strftime("%H:%M")
                distance_meters = run["distance"]
                distance_km = distance_meters / 1000
                distance_str = f"{distance_km:.2f} km"
                duration_seconds = run.get("moving_time", 0) or run.get("elapsed_time", 0)
                duration_minutes = duration_seconds / 60
                duration_str = f"{duration_minutes:.1f} min"
                sport_type = run.get("type", "Unknown")

                # Get rich data for this run
                rich_data = rich_data_list[i] if rich_data_list and i < len(rich_data_list) else {}

                # Build indicators
                indicators = []
                if rich_data.get("has_gps", False):
                    indicators.append("🗺️")
                else:
                    indicators.append("📍")

                if rich_data.get("description") and rich_data["description"].strip():
                    indicators.append("📝")

                if rich_data.get("photos_count", 0) > 0:
                    indicators.append(f"📸({rich_data['photos_count']})")

                if rich_data.get("comments_count", 0) > 0:
                    indicators.append(f"💬({rich_data['comments_count']})")

                if rich_data.get("likes_count", 0) > 0:
                    indicators.append(f"❤️({rich_data['likes_count']})")

                if rich_data.get("elevation_gain", 0) > 0:
                    indicators.append(f"⛰️({rich_data['elevation_gain']:.0f}m)")

                indicators_str = " ".join(indicators) if indicators else ""

                info.append(
                    f"  {i+1}. {time_str} - {distance_str} ({duration_str}) [{sport_type}] {indicators_str}"
                )

        activity_type = "activities" if self.include_all_activities else "runs"
        return f"{source} {activity_type}:\n" + "\n".join(info)

    def run_comparison(self, start_date: date):
        """Main comparison logic with automatic token management."""
        print(f"🔄 Starting comparison from {start_date}")
        print("=" * 50)

        if self.dry_run:
            print(
                f"{Colors.CYAN}🔍 DRY RUN MODE ENABLED - No actual uploads will be performed{Colors.END}"
            )
            print(f"📁 Dry run logs will be saved to: {self.dry_run_logs_dir.absolute()}")
            print("=" * 50)

        # Test Strava connection with automatic token refresh
        print("🔑 Checking Strava authentication...")
        try:
            strava_client = self.get_strava_client()
            if not strava_client.test_connection():
                print("❌ Failed to connect to Strava API")
                return {}
            print("✅ Strava authentication successful!")
        except Exception as e:
            print(f"❌ Strava authentication failed: {e}")
            return {}

        # Load data
        activity_type = "activities" if self.include_all_activities else "runs"
        print(f"📁 Loading Polar {activity_type}...")
        polar_runs = self.load_polar_runs()
        total_polar_runs = sum(len(runs) for runs in polar_runs.values())
        polar_runs_in_range = sum(
            len(runs) for date, runs in polar_runs.items() if date >= start_date
        )
        print(f"   Found {total_polar_runs} total Polar {activity_type}")
        print(f"   Found {polar_runs_in_range} Polar {activity_type} from {start_date} onwards")

        print("🌐 Loading Strava runs...")
        strava_runs = self.load_strava_runs(start_date, self.include_all_activities)
        print(f"   Found {sum(len(runs) for runs in strava_runs.values())} Strava {activity_type}")

        # Get all relevant dates
        all_dates = set(polar_runs.keys()) | set(strava_runs.keys())
        all_dates = {d for d in all_dates if d >= start_date}
        all_dates = sorted(all_dates)

        print(f"\n📊 Comparing {len(all_dates)} days...")
        print(f"🎯 Using dynamic tolerance: 5% of distance (min 0.5 km)")

        results = {"matches": [], "mismatches": [], "actions": []}

        for day_date in all_dates:
            polar_day_runs = polar_runs.get(day_date, [])
            strava_day_runs = strava_runs.get(day_date, [])

            if not polar_day_runs:
                continue

            is_match, difference, tolerance = self.compare_runs(polar_day_runs, strava_day_runs)

            if is_match:
                print(
                    f"{Colors.GREEN}{STATUS_MATCH} {day_date.strftime('%Y-%m-%d')} "
                    f"(diff: {difference:.2f} km, tolerance: {tolerance:.2f} km){Colors.END}"
                )
                results["matches"].append(
                    {
                        "date": day_date,
                        "difference": difference,
                        "tolerance": tolerance,
                        "polar_runs": polar_day_runs,
                        "strava_runs": strava_day_runs,
                    }
                )
            else:
                print(
                    f"\n{Colors.YELLOW}📅 {day_date.strftime('%Y-%m-%d')} - MISMATCH DETECTED{Colors.END}"
                )
                print("=" * 50)

                # Fetch rich data for Strava activities
                strava_rich_data = []
                if strava_day_runs:
                    try:
                        strava_client = self.get_strava_client()
                        for run in strava_day_runs:
                            rich_data = strava_client.get_activity_rich_data(run["id"])
                            strava_rich_data.append(rich_data)
                    except Exception as e:
                        self.logger.warning(f"Could not fetch rich data for Strava activities: {e}")
                        strava_rich_data = [{}] * len(strava_day_runs)

                print(self.format_run_info(polar_day_runs, "Polar"))
                print(self.format_run_info(strava_day_runs, "Strava", strava_rich_data))

                if self.dry_run:
                    print(
                        f"\n{Colors.CYAN}🔍 DRY RUN MODE - No actual uploads will be performed{Colors.END}"
                    )

                while True:
                    print(f"\n{Colors.CYAN}What would you like to do?{Colors.END}")
                    print(f"[{ACTION_UPLOAD}] Upload Polar file to Strava (with GPS track)")
                    print(f"[{ACTION_DUMP}] Dump/manual handling")
                    print(f"[{ACTION_SKIP}] Skip this day")

                    choice = (
                        input(
                            f"{Colors.GREEN}Enter your choice ({ACTION_UPLOAD}/{ACTION_DUMP}/{ACTION_SKIP}): {Colors.END}"
                        )
                        .strip()
                        .upper()
                    )

                    if choice in [ACTION_UPLOAD, ACTION_DUMP, ACTION_SKIP]:
                        results["mismatches"].append(
                            {
                                "date": day_date,
                                "action": choice,
                                "difference": difference,
                                "tolerance": tolerance,
                                "polar_runs": polar_day_runs,
                                "strava_runs": strava_day_runs,
                            }
                        )
                        results["actions"].append({"date": day_date, "action": choice})
                        print(f"{Colors.BLUE}Action taken: {choice}{Colors.END}")
                        break
                    else:
                        print(
                            f"{Colors.RED}Invalid choice. Please enter {ACTION_UPLOAD}, {ACTION_DUMP}, or {ACTION_SKIP}.{Colors.END}"
                        )

        # Summary
        print(f"\n📈 SUMMARY")
        print("=" * 50)
        print(f"Matches: {len(results['matches'])}")
        print(f"Mismatches: {len(results['mismatches'])}")

        if results["actions"]:
            print("\nActions taken:")
            for action in results["actions"]:
                print(f"  {action['date']}: {action['action']}")

        return results


@click.command()
@click.option("--start-date", required=True, help="Start date for comparison (YYYY-MM-DD)")
@click.option("--polar-dir", default="./polar_data", help="Directory containing Polar .tcx files")
@click.option(
    "--tolerance",
    default=0.5,
    help="Distance tolerance in km (legacy, now uses dynamic tolerance)",
)
@click.option(
    "--dry-run",
    is_flag=True,
    help="Enable dry run mode - no actual uploads, creates detailed log files",
)
@click.option(
    "--all-activities",
    is_flag=True,
    help="Include all activity types (cycling, swimming, etc.) instead of just running",
)
def main(
    start_date: str,
    polar_dir: str,
    tolerance: float,
    dry_run: bool,
    all_activities: bool,
):
    """Compare Polar runs with Strava runs with automatic token management."""
    # Load environment variables from .env file first
    load_environment()

    # Set up enhanced logging that captures all output and input
    with ConsoleAndFileLogger() as session_logger:
        try:
            # Parse start date
            start_date_obj = date_parser.parse(start_date).date()

            # Create comparator and run
            comparator = AutoRunComparator(polar_dir, tolerance, dry_run, all_activities)
            results = comparator.run_comparison(start_date_obj)

            print(f"\n{Colors.GREEN}✅ Comparison completed successfully!{Colors.END}")

        except Exception as e:
            print(f"{Colors.RED}❌ Error: {e}{Colors.END}")
            sys.exit(1)


if __name__ == "__main__":
    main()
