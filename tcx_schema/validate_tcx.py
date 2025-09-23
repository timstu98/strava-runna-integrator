#!/usr/bin/env python3
"""
TCX Schema Validation Tool

This script generates a TCX file from test data and validates it against the
TrainingCenterDatabasev2.xsd schema to ensure it's a valid TCX file.
"""

import sys
import os
from pathlib import Path
import xmlschema
from datetime import datetime

# Add parent directory to path to import modules
sys.path.append(str(Path(__file__).parent.parent))

from polar_json_parser import PolarJsonParser
from tcx_generator import TCXGenerator


def validate_tcx_file(tcx_file_path: str, schema_path: str) -> bool:
    """
    Validate a TCX file against the XSD schema.

    Args:
        tcx_file_path: Path to the TCX file to validate
        schema_path: Path to the XSD schema file

    Returns:
        bool: True if valid, False if invalid
    """
    try:
        schema = xmlschema.XMLSchema(schema_path)
        schema.validate(tcx_file_path)
        print(f"✅ TCX file is valid: {tcx_file_path}")
        return True
    except xmlschema.XMLSchemaException as e:
        print(f"❌ TCX file validation failed: {e}")
        return False
    except Exception as e:
        print(f"❌ Error validating TCX file: {e}")
        return False


def generate_and_validate_tcx():
    """Generate a TCX file from test data and validate it."""

    # Paths
    script_dir = Path(__file__).parent
    project_root = script_dir.parent
    schema_path = script_dir / "TrainingCenterDatabasev2.xsd"
    test_data_path = (
        project_root
        / "tests"
        / "test_data"
        / "training-session-2024-06-14-7900440099-27161946-b5a5-4fc7-a132-b3988facbe08.json"
    )

    # Create generated_activities directory
    generated_dir = script_dir / "generated_activities"
    generated_dir.mkdir(exist_ok=True)

    print("🔍 TCX Schema Validation Tool")
    print("=" * 50)

    # Check if schema file exists
    if not schema_path.exists():
        print(f"❌ Schema file not found: {schema_path}")
        print("Please ensure TrainingCenterDatabasev2.xsd is in the tcx_schema directory")
        return False

    # Check if test data exists
    if not test_data_path.exists():
        print(f"❌ Test data file not found: {test_data_path}")
        return False

    print(f"📄 Schema file: {schema_path}")
    print(f"📄 Test data: {test_data_path}")
    print()

    # Parse Polar data
    print("1️⃣ Parsing Polar JSON data...")
    parser = PolarJsonParser()
    activity_data = parser.parse_json_file(str(test_data_path))

    if not activity_data:
        print("❌ Failed to parse Polar data")
        return False

    print(
        f"   ✅ Parsed activity: {activity_data['sport']} - {activity_data['distance_km']:.2f} km"
    )
    print(f"   📍 GPS points: {len(activity_data.get('gps_track', []))}")
    print(f"   ❤️  Heart rate: {activity_data.get('avg_heart_rate', 'N/A')} bpm avg")
    print()

    # Generate descriptive filename
    activity_type = activity_data["sport"].lower().replace("_", "-")
    activity_date = activity_data["start_time"].strftime("%Y-%m-%d")
    distance_km = activity_data["distance_km"]
    filename = f"{activity_type}-{activity_date}-{distance_km:.1f}km.tcx"
    output_path = generated_dir / filename

    print(f"📄 Output file: {output_path}")

    # Generate TCX file
    print("2️⃣ Generating TCX file...")
    tcx_generator = TCXGenerator()
    success = tcx_generator.create_tcx_file(activity_data, str(output_path))

    if not success:
        print("❌ Failed to generate TCX file")
        return False

    print(f"   ✅ TCX file generated: {output_path}")
    print(f"   📊 File size: {output_path.stat().st_size:,} bytes")
    print()

    # Validate TCX file
    print("3️⃣ Validating TCX file against schema...")
    is_valid = validate_tcx_file(str(output_path), str(schema_path))

    if is_valid:
        print()
        print("🎉 SUCCESS: Generated TCX file is valid!")
        print(f"   📁 Valid TCX file: {output_path}")
        return True
    else:
        print()
        print("💥 FAILURE: Generated TCX file is invalid!")
        return False


def validate_existing_tcx(tcx_file_path: str):
    """Validate an existing TCX file."""

    script_dir = Path(__file__).parent
    schema_path = script_dir / "TrainingCenterDatabasev2.xsd"

    if not Path(tcx_file_path).exists():
        print(f"❌ TCX file not found: {tcx_file_path}")
        return False

    if not schema_path.exists():
        print(f"❌ Schema file not found: {schema_path}")
        return False

    print(f"🔍 Validating existing TCX file: {tcx_file_path}")
    return validate_tcx_file(tcx_file_path, str(schema_path))


def generate_tcx_from_polar(polar_file_path: str, output_dir: str = None):
    """Generate a TCX file from any Polar JSON file."""
    polar_path = Path(polar_file_path)
    if not polar_path.exists():
        print(f"❌ Polar file not found: {polar_file_path}")
        return False

    # Set up output directory
    if output_dir:
        generated_dir = Path(output_dir)
    else:
        generated_dir = Path(__file__).parent / "generated_activities"
    generated_dir.mkdir(exist_ok=True)

    # Parse Polar data
    print(f"📄 Parsing Polar file: {polar_path}")
    parser = PolarJsonParser()
    activity_data = parser.parse_json_file(str(polar_path))

    if not activity_data:
        print("❌ Failed to parse Polar data")
        return False

    # Generate descriptive filename
    activity_type = activity_data["sport"].lower().replace("_", "-")
    activity_date = activity_data["start_time"].strftime("%Y-%m-%d")
    distance_km = activity_data["distance_km"]
    filename = f"{activity_type}-{activity_date}-{distance_km:.1f}km.tcx"
    output_path = generated_dir / filename

    print(f"📄 Generating TCX: {output_path}")

    # Generate TCX file
    tcx_generator = TCXGenerator()
    success = tcx_generator.create_tcx_file(activity_data, str(output_path))

    if success:
        print(f"✅ TCX file generated: {output_path}")
        print(f"📊 File size: {output_path.stat().st_size:,} bytes")
        return str(output_path)
    else:
        print("❌ Failed to generate TCX file")
        return False


if __name__ == "__main__":
    if len(sys.argv) > 1:
        if sys.argv[1] == "--generate" and len(sys.argv) > 2:
            # Generate TCX from Polar file
            polar_file = sys.argv[2]
            output_dir = sys.argv[3] if len(sys.argv) > 3 else None
            generate_tcx_from_polar(polar_file, output_dir)
        elif sys.argv[1].endswith(".tcx"):
            # Validate existing TCX file
            tcx_file = sys.argv[1]
            validate_existing_tcx(tcx_file)
        else:
            print("Usage:")
            print(
                "  python validate_tcx.py                           # Generate and validate from test data"
            )
            print("  python validate_tcx.py <file.tcx>                # Validate existing TCX file")
            print(
                "  python validate_tcx.py --generate <polar.json>   # Generate TCX from Polar file"
            )
    else:
        # Generate and validate new file from test data
        generate_and_validate_tcx()
