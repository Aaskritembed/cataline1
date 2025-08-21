# Device Reconnection Retry Mechanism

## Overview

The Device Reconnection Retry Mechanism automatically retries failed campaign deployments when devices come back online after being unavailable. This ensures that marketing campaigns reach all intended devices even if they experience temporary connectivity issues.

## How It Works

### 1. Device Status Tracking

- **Device Status**: Each device has a `status` field (`online`, `offline`, `unknown`)
- **Last Seen**: Tracks when the device was last seen online
- **Offline Timeout**: Devices are considered offline if not seen within 5 minutes (configurable)

### 2. Deployment Status Tracking

Campaign deployments have the following statuses:
- `pending`: Initial state when campaign is deployed
- `deployed`: Command successfully sent to device
- `failed`: Command failed to send
- `retrying`: Device reconnected, retry in progress
- `acknowledged`: Device confirmed receipt of command

### 3. Retry Tracking

Each campaign device deployment tracks:
- `retry_count`: Number of retry attempts made
- `last_retry_at`: Timestamp of last retry attempt
- `next_retry_at`: Scheduled time for next retry (with exponential backoff)

### 4. Automatic Retry Triggers

Retries are triggered in two scenarios:

#### A. Device Reconnection (Real-time)
1. Device sends status update via MQTT
2. System detects device was offline and is now online
3. System immediately checks for pending/failed deployments
4. Retry is triggered for eligible deployments

#### B. Scheduled Retries (Background Task)
1. Background task runs every 30 seconds
2. Finds deployments with `next_retry_at` <= current time
3. Retries deployments for devices that are currently online

## Configuration

Environment variables control retry behavior:

```bash
# Maximum number of retry attempts per deployment
MAX_RETRY_ATTEMPTS=5

# Initial delay before first retry (seconds)
INITIAL_RETRY_DELAY_SECONDS=30

# Maximum delay between retries (seconds)
MAX_RETRY_DELAY_SECONDS=3600

# Exponential backoff multiplier
RETRY_BACKOFF_MULTIPLIER=2.0

# Device offline timeout (seconds)
DEVICE_OFFLINE_TIMEOUT_SECONDS=300
```

## Retry Logic Flow

```
Device Reconnects
       ↓
Update Device Status (online, last_seen)
       ↓
Check: Was device previously offline?
       ↓ (Yes)
Find Pending/Failed Deployments
       ↓
For Each Deployment:
  ├─ Check: retry_count < MAX_RETRY_ATTEMPTS?
  ├─ Check: Campaign still active?
  ├─ Update: retry_count++, status='retrying'
  ├─ Calculate: next_retry_at (exponential backoff)
  └─ Execute: Send campaign commands
       ↓
Update Deployment Status
  ├─ Success → 'deployed'
  └─ Failure → 'failed'
```

## Exponential Backoff

Retry delays increase exponentially to avoid overwhelming devices:

- Retry 1: 30 seconds
- Retry 2: 60 seconds  
- Retry 3: 120 seconds
- Retry 4: 240 seconds
- Retry 5: 480 seconds
- Max delay: 3600 seconds (1 hour)

## Database Schema Changes

### Device Table
```sql
ALTER TABLE devices ADD COLUMN status VARCHAR DEFAULT 'unknown';
ALTER TABLE devices ADD COLUMN last_seen TIMESTAMP WITH TIME ZONE;
```

### Campaign_Devices Table
```sql
ALTER TABLE campaign_devices ADD COLUMN retry_count INTEGER DEFAULT 0;
ALTER TABLE campaign_devices ADD COLUMN last_retry_at TIMESTAMP WITH TIME ZONE;
ALTER TABLE campaign_devices ADD COLUMN next_retry_at TIMESTAMP WITH TIME ZONE;
-- deployment_status now includes 'retrying' as a valid value
```

## API Endpoints

### Check Device Status
```http
GET /devices/{device_id}/status
```

### Force Retry Deployment
```http
POST /campaigns/{campaign_id}/retry/{device_id}
```

### Get Retry Statistics
```http
GET /campaigns/{campaign_id}/retry-stats
```

## Monitoring and Logging

The system logs retry activities:

```
INFO: Device dev001 reconnected - checking for pending deployments
INFO: Found 2 pending deployments for device dev001
INFO: Retrying deployment for campaign 123 to device dev001
INFO: Retry successful for campaign 123 to device dev001
```

## Testing

Two test scripts are provided:

### 1. MQTT Simulation Test
```bash
python api/test_device_retry.py
```
- Simulates device going offline/online
- Tests MQTT-based retry triggering
- Requires actual MQTT broker connection

### 2. Integration Test
```bash
python api/test_retry_integration.py
```
- Creates complete test scenario with database
- Tests end-to-end retry functionality
- Self-contained with cleanup

## Troubleshooting

### Common Issues

1. **Retries not triggering**
   - Check device status in database
   - Verify MQTT connection
   - Check campaign is still active
   - Verify retry count < MAX_RETRY_ATTEMPTS

2. **Too many retries**
   - Adjust MAX_RETRY_ATTEMPTS
   - Check device connectivity issues
   - Review campaign content validity

3. **Slow retry response**
   - Check background task is running
   - Verify database performance
   - Review retry delay configuration

### Debug Queries

Check pending deployments:
```sql
SELECT cd.*, d.device_id, d.status, mc.name 
FROM campaign_devices cd
JOIN devices d ON cd.device_id = d.id
JOIN marketing_campaigns mc ON cd.campaign_id = mc.id
WHERE cd.deployment_status IN ('pending', 'failed', 'retrying');
```

Check retry statistics:
```sql
SELECT 
  deployment_status,
  AVG(retry_count) as avg_retries,
  MAX(retry_count) as max_retries,
  COUNT(*) as count
FROM campaign_devices 
GROUP BY deployment_status;
```

## Performance Considerations

- Background task runs every 30 seconds (configurable)
- Retry logic uses database transactions for consistency
- MQTT handlers use threading to avoid blocking
- Exponential backoff prevents system overload

## Security Considerations

- Device status updates are authenticated via MQTT
- Retry attempts are logged for audit purposes
- Maximum retry limits prevent infinite loops
- Database operations use proper transaction isolation
