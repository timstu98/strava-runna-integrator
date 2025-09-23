# Strava-Polar Run Integrator

A command-line tool to compare your Polar watch runs (downloaded as .tcx files) with Strava runs (via the Strava API). The tool helps you identify mismatches and guides you through synchronization decisions.

## Features

- **Automatic Comparison**: Compares Polar and Strava activities by calendar day
- **All Activity Types**: Support for running, cycling, swimming, strength training, and more
- **Dynamic Distance Tolerance**: Smart tolerance based on 5% of activity distance with a minimum of 0.5 km
- **Interactive Decision Making**: Choose to upload, skip, or handle manually
- **Complete Logging**: All interactions are logged to timestamped files
- **Color-coded Output**: Easy-to-read console output with status indicators
- **Dry Run Mode**: Test the tool safely without making any changes to your Strava account
- **Comprehensive Testing**: Built-in test upload functionality for safe verification

## Prerequisites

- Python 3.7 or higher
- Strava API access token (or client secret for automatic management)
- Polar .tcx files exported from Polar Flow

## Installation

1. **Clone the repository**:

   ```bash
   git clone <repository-url>
   cd strava-runna-integrator
   ```

2. **Set up virtual environment and install dependencies**:

   ```bash
   # Create virtual environment
   python3 -m venv .venv

   # Activate virtual environment
   source .venv/bin/activate  # On macOS/Linux
   # or
   .venv\Scripts\activate     # On Windows

   # Install dependencies
   pip install -r requirements.txt
   ```

3. **Set up Strava authentication** (choose one method):

   **Option A: Automatic Token Management (Recommended)**

   ```bash
   # Get your client secret from https://www.strava.com/settings/api
   export STRAVA_CLIENT_SECRET="your_client_secret_here"

   # Run the setup script
   python setup_strava_auth.py --client-secret your_client_secret_here
   ```

   **Option B: Manual Token Management**

   ```bash
   # Get your access token from https://www.strava.com/settings/api
   export STRAVA_TOKEN="your_strava_token_here"
   ```

## Directory Structure

```
strava-runna-integrator/
├── sync_check.py              # Main comparison tool with auto token management
├── polar_json_parser.py       # Polar JSON data parser
├── strava_client.py           # Strava API client with file upload support
├── strava_auth.py             # Strava authentication manager
├── strava_backup.py           # Strava backup tool
├── tcx_generator.py           # TCX file generator for GPS tracks
├── test_strava_upload.py      # Test script for safe uploads
├── config.py                  # Configuration management
├── logger.py                  # Logging utilities
├── requirements.txt           # Python dependencies
├── .env                       # Environment variables (create this)
├── .gitignore                 # Git ignore rules
├── polar_data/                # Your Polar export data
│   └── [polar-export-folder]/
│       └── [json-files]
├── strava_backup/             # Strava backup files
│   └── strava_backup_*.json
├── logs/                      # Recent session logs
│   └── session_*.txt
└── dry_run_logs/              # Dry run logs
    └── run_*.txt
```

## Usage

### Basic Usage

```bash
# Make sure your virtual environment is activated
source .venv/bin/activate

# With automatic token management (recommended)
python sync_check.py --start-date 2024-12-25
```

### Advanced Usage

```bash
# Make sure your virtual environment is activated
source .venv/bin/activate

# Compare only running activities (default)
python sync_check.py --start-date 2024-12-25

# Compare all activity types (running, cycling, swimming, etc.)
python sync_check.py --start-date 2024-12-25 --all-activities

# Dry run mode with all activities
python sync_check.py --start-date 2024-12-25 --all-activities --dry-run

# Run with custom options
python sync_check.py \
  --start-date 2024-12-25 \
  --polar-dir ./my_polar_files \
  --tolerance 0.3 \
  --strava-token your_token_here
```

### Command Line Options

- `--start-date`: **Required**. Start date for comparison (YYYY-MM-DD format)
- `--polar-dir`: Directory containing Polar .tcx files (default: `./polar_data`)
- `--strava-token`: Strava API token (default: from `STRAVA_TOKEN` environment variable)
- `--tolerance`: Distance tolerance in miles (legacy option, now uses dynamic tolerance)
- `--dry-run`: Enable dry run mode - no actual uploads, creates detailed log files
- `--all-activities`: Include all activity types (cycling, swimming, etc.) instead of just running

## Automated Authentication

The tool now includes automatic token management to eliminate the need for manual token refresh:

### Setup (One-time)

```bash
# Get your client secret from https://www.strava.com/settings/api
export STRAVA_CLIENT_SECRET="your_client_secret_here"

# Run the automated setup
python setup_strava_auth.py --client-secret your_client_secret_here
```

### Available Tools

- **`sync_check_auto.py`**: Main sync tool with automatic token refresh
- **`strava_auth.py`**: Token management utility
- **`setup_strava_auth.py`**: One-time setup script

### Benefits

- ✅ **No more manual token refresh**
- ✅ **Automatic OAuth flow handling**
- ✅ **Seamless token renewal**
- ✅ **Same functionality as manual version**

## Workflow

1. **Export Polar Data**: Download your .tcx files from Polar Flow
2. **Place Files**: Put the .tcx files in the `polar_data/` directory
3. **Run Comparison**: Execute the tool with your desired start date
4. **Review Results**: The tool will show:
   - ✅ **Matches**: Runs that align within tolerance
   - ❌ **Mismatches**: Runs that differ or are missing
5. **Make Decisions**: For each mismatch, choose:
   - **U**: Upload Polar file to Strava
   - **D**: Dump/manual handling
   - **S**: Skip this day

## Example Output

```
🔄 Starting comparison from 2024-12-25
==================================================
📁 Loading Polar runs...
   Found 5 Polar runs
🌐 Loading Strava runs...
   Found 4 Strava runs

📊 Comparing 5 days...

✅ MATCH 2024-12-25 (diff: 0.12 miles)

📅 2024-12-26 - MISMATCH DETECTED
==================================================
Polar runs:
  1. 08:30 - 3.10 miles
Strava runs:
  No Strava runs

What would you like to do?
[U] Upload Polar file to Strava
[D] Dump/manual handling
[S] Skip this day

Enter your choice (U/D/S): U
Action taken: U

📈 SUMMARY
==================================================
Matches: 1
Mismatches: 1

Actions taken:
  2024-12-26: U

✅ Comparison completed successfully!
```

## Logging

All sessions are automatically logged to the `logs/` directory with timestamped filenames. Logs include:

- All console output
- User input and decisions
- Error messages
- Session start/end times

## Dynamic Tolerance

The tool uses a sophisticated tolerance system that adapts to the distance of your runs:

- **Rule**: 5% of the activity distance
- **Minimum**: 0.5 km (0.31 miles)
- **Examples**:
  - 5km run: tolerance = 0.5km (minimum)
  - 10km run: tolerance = 0.5km (5%)
  - Half marathon: tolerance = 1.06km (5%)
  - Marathon: tolerance = 2.11km (5%)

This ensures that longer runs have proportionally larger tolerances, while short runs still have a reasonable minimum tolerance.

## Configuration

Key settings can be modified in `config.py`:

- Dynamic tolerance calculation
- API limits: `STRAVA_API_PER_PAGE = 200`
- Directory paths: `DEFAULT_POLAR_DIR`, `DEFAULT_LOGS_DIR`

## Troubleshooting

### Common Issues

1. **"Strava token is required"**

   - Set the `STRAVA_TOKEN` environment variable
   - Or use the `--strava-token` command line option

2. **"Failed to connect to Strava API"**

   - Check your token is valid and not expired
   - Verify internet connection

3. **"No .tcx files found"**

   - Ensure .tcx files are in the correct directory
   - Check file permissions

4. **"XML parsing error"**
   - Verify .tcx files are valid and not corrupted
   - Try re-exporting from Polar Flow

## Safety and Testing

### ⚠️ Important Safety Information

**Before using this tool with your real Strava account, please read this section carefully.**

#### Strava API Limitations and Constraints

1. **Activity Upload Limits**: Strava has rate limits for API calls (typically 100 requests per 15 minutes)
2. **Data Validation**: Strava validates uploaded activities and may reject invalid data
3. **GPS Track Requirements**: Activities with GPS tracks are more likely to be accepted
4. **Duplicate Prevention**: Strava may flag or reject activities that appear to be duplicates
5. **Account Impact**: Uploaded activities become part of your permanent Strava record

#### Recommended Testing Strategy

**Step 1: Dry Run Mode (Always Start Here)**

```bash
# Test the tool without making any changes
python sync_check.py --start-date 2024-12-01 --dry-run
```

**Step 2: Test Upload (Single Activity)**

```bash
# Upload a test activity to verify everything works
python test_strava_upload.py --upload

# Check the activity on Strava, then delete it
python test_strava_upload.py --delete ACTIVITY_ID
```

**Step 3: Small Date Range Test**

```bash
# Test with a small date range first
python sync_check.py --start-date 2024-12-01 --dry-run
```

**Step 4: Full Sync (Only After Testing)**

```bash
# Run the full sync without --dry-run
python sync_check.py --start-date 2024-12-01
```

### Testing Tools

#### 1. Test Upload Script (`test_strava_upload.py`)

This script allows you to safely test Strava uploads:

```bash
# Upload a test activity (yesterday's date, 5km run)
python test_strava_upload.py --upload

# List recent activities
python test_strava_upload.py --list

# Delete a test activity (Note: May require manual deletion)
python test_strava_upload.py --delete ACTIVITY_ID

# Dry run (see what would be uploaded)
python test_strava_upload.py --dry-run
```

**Note**: Delete operations may fail due to Strava API permissions. If delete fails, you can manually delete test activities from the Strava web interface.

#### 2. Dry Run Mode

The main tool includes comprehensive dry run functionality:

```bash
# Run in dry run mode
python sync_check.py --start-date 2024-12-01 --dry-run
```

**What Dry Run Mode Does:**

- ✅ Processes all your data normally
- ✅ Shows you exactly what would be uploaded
- ✅ Creates detailed logs of all actions
- ✅ **Does NOT make any changes to Strava**
- ✅ Generates comprehensive summary reports

#### 3. Log Analysis

After running in dry run mode, review the generated logs:

```bash
# View available logs
python view_dry_run_logs.py --list

# View the latest summary
python view_dry_run_logs.py --summary

# View logs for a specific date
python view_dry_run_logs.py --date 2024-12-01
```

### Backup and Recovery

#### Before Running the Tool

1. **Backup Your Strava Data**:

   ```bash
   python strava_backup.py backup --start-date 2024-01-01
   ```

2. **Review the Backup**:
   ```bash
   python strava_backup.py list
   ```

#### If Something Goes Wrong

1. **Restore from Backup**:

   ```bash
   python strava_backup.py restore --backup-file strava_backup_YYYYMMDD_HHMMSS.json
   ```

2. **Manual Cleanup**: Delete unwanted activities directly on Strava

### Understanding the Logs

#### Dry Run Logs Structure

```
dry_run_logs/
├── DRY_RUN_SUMMARY_YYYYMMDD_HHMMSS.txt    # Overall session summary
├── run_YYYYMMDD_u.txt                     # Individual upload logs
├── run_YYYYMMDD_s.txt                     # Individual skip logs
└── run_YYYYMMDD_d.txt                     # Individual dump logs
```

#### What to Look For

1. **Upload Logs**: Check that the data looks correct
2. **Distance Comparisons**: Verify tolerances are reasonable
3. **Date Ranges**: Ensure you're not uploading old activities
4. **Activity Types**: Confirm only running activities are being processed

### Troubleshooting Test Issues

1. **"Failed to connect to Strava API"**

   - Check your token is valid and has correct permissions
   - Verify internet connection

2. **"Upload failed"**

   - Check Strava API status
   - Verify your token has upload permissions
   - Try with a simpler test activity

3. **"Activity rejected by Strava"**
   - Check the activity data format
   - Ensure GPS track data is valid
   - Try uploading manually first

### Best Practices

1. **Always start with dry run mode**
2. **Test with a single activity first**
3. **Use small date ranges for initial testing**
4. **Keep backups of your Strava data**
5. **Review all logs before proceeding**
6. **Test during off-peak hours to avoid rate limits**

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For issues and questions:

1. Check the troubleshooting section
2. Review the logs in the `logs/` directory
3. Open an issue on GitHub with relevant details
