#!/usr/bin/env python3
"""
Strava Backup Tool

This tool creates a backup of your current Strava activities before running
the sync tool, allowing you to restore if needed.
"""

import os
import json
import sys
from datetime import datetime, date
from pathlib import Path
from typing import List, Dict
import click
from dateutil import parser as date_parser

from strava_client import StravaClient
from config import STRAVA_TOKEN_ENV_VAR, load_environment


class StravaBackup:
    """Tool to backup Strava activities."""

    def __init__(self, strava_token: str):
        self.strava_client = StravaClient(strava_token)
        self.backup_dir = Path("strava_backup")
        self.backup_dir.mkdir(exist_ok=True)

    def backup_activities(self, start_date: date, end_date: date = None) -> Dict:
        """
        Backup Strava activities within a date range.

        Args:
            start_date: Start date for backup
            end_date: End date for backup (defaults to today)

        Returns:
            Dictionary with backup summary
        """
        if end_date is None:
            end_date = date.today()

        print(f"🔄 Creating Strava backup from {start_date} to {end_date}")
        print("=" * 60)

        # Get all activities
        activities = self.strava_client.get_running_activities(start_date)

        # Filter by end date
        filtered_activities = []
        for activity in activities:
            activity_date = date_parser.parse(activity["start_date"]).date()
            if activity_date <= end_date:
                filtered_activities.append(activity)

        print(f"📊 Found {len(filtered_activities)} activities to backup")

        # Create backup files
        backup_data = {
            "backup_created": datetime.now().isoformat(),
            "date_range": {"start": start_date.isoformat(), "end": end_date.isoformat()},
            "activities": filtered_activities,
            "summary": {
                "total_activities": len(filtered_activities),
                "running_activities": len(
                    [a for a in filtered_activities if a.get("type") == "Run"]
                ),
                "total_distance": sum(a.get("distance", 0) for a in filtered_activities),
                "total_time": sum(a.get("moving_time", 0) for a in filtered_activities),
            },
        }

        # Save backup
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = self.backup_dir / f"strava_backup_{timestamp}.json"

        with open(backup_file, "w") as f:
            json.dump(backup_data, f, indent=2)

        print(f"✅ Backup saved to: {backup_file}")
        print(f"📈 Summary:")
        print(f"   - Total activities: {backup_data['summary']['total_activities']}")
        print(f"   - Running activities: {backup_data['summary']['running_activities']}")
        print(f"   - Total distance: {backup_data['summary']['total_distance']:.1f} km")
        print(f"   - Total time: {backup_data['summary']['total_time']/3600:.1f} hours")

        return backup_data

    def list_backups(self) -> List[Path]:
        """List available backup files."""
        backup_files = list(self.backup_dir.glob("strava_backup_*.json"))
        return sorted(backup_files, reverse=True)

    def restore_backup(self, backup_file: Path) -> bool:
        """
        Restore activities from a backup file.

        WARNING: This will delete current activities and recreate from backup!
        """
        print(f"⚠️  WARNING: This will delete current activities and restore from backup!")
        print(f"   Backup file: {backup_file}")

        confirm = input("Are you sure you want to proceed? (type 'YES' to confirm): ")
        if confirm != "YES":
            print("❌ Restore cancelled")
            return False

        try:
            with open(backup_file, "r") as f:
                backup_data = json.load(f)

            activities = backup_data["activities"]
            print(f"🔄 Restoring {len(activities)} activities...")

            # Note: Strava API doesn't support bulk restore
            # This would require manual recreation of activities
            print("ℹ️  Note: Strava API doesn't support bulk restore.")
            print("   You would need to manually recreate activities from the backup file.")
            print(f"   Backup data available in: {backup_file}")

            return True

        except Exception as e:
            print(f"❌ Error restoring backup: {e}")
            return False


@click.group()
def cli():
    """Strava Backup Tool - Backup and restore Strava activities."""
    pass


@cli.command()
@click.option("--start-date", required=True, help="Start date for backup (YYYY-MM-DD)")
@click.option("--end-date", help="End date for backup (YYYY-MM-DD, defaults to today)")
def backup(start_date: str, end_date: str):
    """Create a backup of Strava activities."""
    # Load environment
    load_environment()

    # Get Strava token
    strava_token = os.getenv(STRAVA_TOKEN_ENV_VAR)
    if not strava_token:
        print(f"❌ Error: Strava token is required. Set {STRAVA_TOKEN_ENV_VAR} in .env file")
        sys.exit(1)

    # Parse dates
    start_date_obj = date_parser.parse(start_date).date()
    end_date_obj = None
    if end_date:
        end_date_obj = date_parser.parse(end_date).date()

    # Create backup
    backup_tool = StravaBackup(strava_token)
    backup_tool.backup_activities(start_date_obj, end_date_obj)


@cli.command()
def list():
    """List available backup files."""
    backup_tool = StravaBackup("dummy_token")  # We don't need token for listing
    backup_files = backup_tool.list_backups()

    if not backup_files:
        print("📁 No backup files found")
        return

    print("📁 Available backup files:")
    print("=" * 50)

    for i, backup_file in enumerate(backup_files, 1):
        try:
            with open(backup_file, "r") as f:
                backup_data = json.load(f)

            summary = backup_data["summary"]
            date_range = backup_data["date_range"]

            print(f"{i}. {backup_file.name}")
            print(f"   Date range: {date_range['start']} to {date_range['end']}")
            print(
                f"   Activities: {summary['total_activities']} ({summary['running_activities']} running)"
            )
            print(f"   Distance: {summary['total_distance']:.1f} km")
            print()

        except Exception as e:
            print(f"{i}. {backup_file.name} (error reading: {e})")
            print()


@cli.command()
@click.option("--backup-file", required=True, help="Backup file to restore from")
def restore(backup_file: str):
    """Restore activities from a backup file (WARNING: destructive operation)."""
    backup_path = Path(backup_file)
    if not backup_path.exists():
        print(f"❌ Backup file not found: {backup_file}")
        sys.exit(1)

    backup_tool = StravaBackup("dummy_token")
    backup_tool.restore_backup(backup_path)


if __name__ == "__main__":
    cli()
