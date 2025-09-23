#!/usr/bin/env python3
"""
Test TCX Generator with real Polar training session data using pytest
"""

import json
import pytest
from pathlib import Path
from datetime import datetime

# Add parent directory to path to import modules
import sys

sys.path.append(str(Path(__file__).parent.parent))

from polar_json_parser import PolarJsonParser
from tcx_generator import TCXGenerator

# Try to import xmlschema for validation tests
try:
    import xmlschema

    XMLSCHEMA_AVAILABLE = True
except ImportError:
    XMLSCHEMA_AVAILABLE = False


@pytest.fixture
def test_data_path():
    """Path to test data file."""
    return (
        Path(__file__).parent
        / "test_data"
        / "training-session-2024-06-14-7900440099-27161946-b5a5-4fc7-a132-b3988facbe08.json"
    )


@pytest.fixture
def parsed_activity_data(test_data_path):
    """Parse the test activity data."""
    parser = PolarJsonParser()
    data = parser.parse_json_file(str(test_data_path))
    assert data is not None, "Failed to parse activity data"
    return data


@pytest.fixture
def tcx_generator():
    """TCX generator instance."""
    return TCXGenerator()


class TestTCXGenerator:
    """Test cases for TCX generator."""

    def test_parse_real_activity_data(self, test_data_path, parsed_activity_data):
        """Test parsing real Polar training session data."""
        assert test_data_path.exists(), "Test data file should exist"

        # Check basic activity data
        assert parsed_activity_data["sport"] == "ROAD_RUNNING"
        assert parsed_activity_data["distance_km"] > 0
        assert parsed_activity_data["duration_minutes"] > 0
        assert parsed_activity_data["avg_heart_rate"] > 0
        assert parsed_activity_data["max_heart_rate"] > 0

    def test_gps_track_extraction(self, parsed_activity_data):
        """Test GPS track extraction from real data."""
        gps_track = parsed_activity_data.get("gps_track", [])

        # Should have GPS track points
        assert len(gps_track) > 0, "Should have GPS track points"

        # Check first GPS point structure
        first_point = gps_track[0]
        assert "latitude" in first_point
        assert "longitude" in first_point
        assert "timestamp" in first_point
        assert "altitude" in first_point

        # Check coordinates are valid
        assert -90 <= first_point["latitude"] <= 90
        assert -180 <= first_point["longitude"] <= 180

    def test_heart_rate_extraction(self, parsed_activity_data):
        """Test heart rate data extraction from real data."""
        gps_track = parsed_activity_data.get("gps_track", [])

        # Check if heart rate data is present in GPS track
        heart_rate_points = [point for point in gps_track if point.get("heart_rate") is not None]

        if heart_rate_points:
            # If heart rate data is present, verify it's valid
            for point in heart_rate_points[:5]:  # Check first 5 points
                assert isinstance(point["heart_rate"], (int, float))
                assert 30 <= point["heart_rate"] <= 220  # Reasonable HR range

    def test_tcx_generation_real_data(self, parsed_activity_data, tcx_generator, tmp_path):
        """Test TCX file generation with real activity data."""
        output_path = tmp_path / "test_real_data.tcx"

        # Generate TCX file
        success = tcx_generator.create_tcx_file(parsed_activity_data, str(output_path))

        assert success, "TCX file generation should succeed"
        assert output_path.exists(), "TCX file should be created"
        assert output_path.stat().st_size > 0, "TCX file should not be empty"

    def test_tcx_file_content(self, parsed_activity_data, tcx_generator, tmp_path):
        """Test TCX file content structure."""
        output_path = tmp_path / "test_content.tcx"

        success = tcx_generator.create_tcx_file(parsed_activity_data, str(output_path))
        assert success, "TCX file generation should succeed"

        # Read and verify content
        with open(output_path, "r") as f:
            content = f.read()

        # Check for essential TCX elements
        assert "TrainingCenterDatabase" in content
        assert "Activity" in content
        assert "Track" in content
        assert "Trackpoint" in content

        # Check for heart rate data if available
        gps_track = parsed_activity_data.get("gps_track", [])
        has_heart_rate = any(point.get("heart_rate") for point in gps_track)

        if has_heart_rate:
            assert "HeartRateBpm" in content, "Should contain heart rate data"

    def test_tcx_generation_with_heart_rate(self, parsed_activity_data, tcx_generator, tmp_path):
        """Test TCX file generation with heart rate data from real data."""
        output_path = tmp_path / "test_heart_rate.tcx"

        success = tcx_generator.create_tcx_file(parsed_activity_data, str(output_path))

        assert success, "TCX file generation should succeed"
        assert output_path.exists(), "TCX file should be created"

        # Check heart rate data is included
        with open(output_path, "r") as f:
            content = f.read()

        assert "HeartRateBpm" in content, "Should contain heart rate data"
        # Check for the actual average heart rate from the data
        avg_hr = str(parsed_activity_data.get("avg_heart_rate", 0))
        assert avg_hr in content, f"Should contain average heart rate {avg_hr}"

    def test_tcx_generation_no_gps(self, tcx_generator, tmp_path):
        """Test TCX file generation without GPS data."""
        activity_data = {
            "date": datetime.now().date(),
            "start_time": datetime.now(),
            "distance_km": 5.0,
            "duration_seconds": 1800,
            "duration_minutes": 30.0,
            "sport": "ROAD_RUNNING",
            "avg_heart_rate": 150,
            "max_heart_rate": 170,
            "gps_track": [],  # No GPS data
        }

        output_path = tmp_path / "test_no_gps.tcx"

        success = tcx_generator.create_tcx_file(activity_data, str(output_path))

        assert success, "TCX file generation should succeed even without GPS"
        assert output_path.exists(), "TCX file should be created"

    def test_sport_type_mapping(self, tcx_generator):
        """Test sport type mapping."""
        # Test various sport types
        test_cases = [
            ("ROAD_RUNNING", "Running"),
            ("TRAIL_RUNNING", "Running"),
            ("CYCLING", "Biking"),
            ("SWIMMING", "Other"),
            ("UNKNOWN", "Other"),
        ]

        for polar_sport, expected_tcx in test_cases:
            activity_data = {
                "sport": polar_sport,
                "date": datetime.now().date(),
                "start_time": datetime.now(),
                "distance_km": 5.0,
                "duration_seconds": 1800,
                "duration_minutes": 30.0,
                "gps_track": [],
            }

            # We can't easily test the mapping without generating a full file,
            # but we can test the mapping method if it exists
            if hasattr(tcx_generator, "_map_sport_type"):
                mapped = tcx_generator._map_sport_type(polar_sport)
                assert mapped == expected_tcx, f"Sport {polar_sport} should map to {expected_tcx}"

    def test_file_cleanup(self, parsed_activity_data, tcx_generator, tmp_path):
        """Test that temporary files are handled properly."""
        output_path = tmp_path / "test_cleanup.tcx"

        success = tcx_generator.create_tcx_file(parsed_activity_data, str(output_path))
        assert success, "TCX file generation should succeed"

        # File should exist
        assert output_path.exists(), "TCX file should exist"

        # Should be able to delete it
        output_path.unlink()
        assert not output_path.exists(), "TCX file should be deletable"

    @pytest.mark.skipif(not XMLSCHEMA_AVAILABLE, reason="xmlschema package not available")
    def test_tcx_schema_validation(self, parsed_activity_data, tcx_generator, tmp_path):
        """Test that generated TCX file validates against XSD schema."""
        output_path = tmp_path / "test_schema_validation.tcx"
        schema_path = Path(__file__).parent.parent / "tcx_schema" / "TrainingCenterDatabasev2.xsd"

        # Skip if schema file doesn't exist
        if not schema_path.exists():
            pytest.skip("XSD schema file not found")

        # Generate TCX file
        success = tcx_generator.create_tcx_file(parsed_activity_data, str(output_path))
        assert success, "TCX file generation should succeed"

        # Validate against schema
        try:
            schema = xmlschema.XMLSchema(str(schema_path))
            schema.validate(str(output_path))
            # If we get here, validation passed
            assert True, "TCX file should be valid according to schema"
        except xmlschema.XMLSchemaException as e:
            pytest.fail(f"TCX file validation failed: {e}")
        except Exception as e:
            pytest.fail(f"Error during validation: {e}")


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v"])
