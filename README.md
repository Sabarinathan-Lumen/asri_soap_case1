# asri_soap_case1

Automation for completing activity statuses in the Dynamic Process Manager (DPM) system via SOAP web services. It authenticates against the Login Service, identifies in-progress activities from an Oracle database, and updates their status to **Completed** with full audit logging.

## Overview

The service performs the following workflow:

1. **Authenticate** – obtains a token (cached for 24 hours) from the Login Service
2. **Query database** – finds activities in "In Progress" / "Rework In Progress" states
3. **Pre-check** – verifies the current status before updating
4. **Update** – sets the activity status to "Completed" via the DPM SOAP service
5. **Verify** – confirms the state transition
6. **Log** – records every operation for the audit trail

## Architecture

Modular, service-oriented design:

```
asri_soap_case1/
├── config.ini.example      # Template config (copy to config.ini)
├── config.py               # Configuration loader
├── start_soap.py           # Main entry point
├── services/
│   ├── auth_service.py     # Authentication & token management
│   ├── database_service.py # Oracle database queries
│   ├── activity_service.py # Activity status updates
│   └── wsse_service.py     # WS-Security header generation
└── logs/                   # Application logs (git-ignored)
```

## Prerequisites

- Python 3.x
- Oracle client connectivity (`cx_Oracle`)
- Access to the Login Service and DPM SOAP endpoints

Install dependencies:

```bash
pip install zeep requests lxml pandas cx_Oracle
```

## Configuration

Credentials and endpoints are read from `config.ini`, which is **not** committed to the repository.

1. Copy the template:
   ```bash
   copy config.ini.example config.ini
   ```
2. Fill in your Login Service credentials, WSSE user, and Oracle database connection details.

> **Security note:** `config.ini`, `token_cache.json`, and `logs/` are excluded via `.gitignore` because they contain live credentials and tokens. Never commit them.

## Usage

```bash
python start_soap.py
```

The run authenticates, fetches the pending activities, updates each one, and writes a timestamped audit log to `logs/asri_sts.log`.

## Key Features

- Smart 24-hour token caching to reduce authentication overhead
- Batch processing of multiple activities per run
- Automatic retry on transient failures
- Independent per-activity error handling (one failure doesn't stop others)
- Full audit logging with timestamps

## Related Projects

Part of the ASRI Automation Suite:

| Project | Purpose |
|---------|---------|
| **asri_soap_case1** (this) | Activity status completion |
| **asri_soap_case2** | Project & resource updates |
