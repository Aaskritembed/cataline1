import os
from datetime import datetime, timedelta, timezone
from typing import Optional, List, Dict, Any
import json
import secrets
import urllib.parse
import asyncio
import logging

from fastapi import FastAPI, HTTPException, Depends, status, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import RedirectResponse
from sqlalchemy import Column, Integer, String, ForeignKey, Text, update
from sqlalchemy.dialects.postgresql import TIMESTAMP
from sqlalchemy.orm import relationship
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.exc import IntegrityError
from passlib.context import CryptContext
from jose import JWTError, jwt
from pydantic import BaseModel, EmailStr
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from dotenv import load_dotenv
import httpx
import io
import paho.mqtt.client as mqtt

# Load environment variables from .env file
load_dotenv()

# Configuration from environment variables
SECRET_KEY = os.getenv("SECRET_KEY", "fallback-secret-key-for-development")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))

# Google OAuth Configuration
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:5173/auth/google/callback")

if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
    print("Warning: Google OAuth credentials not configured. Google Drive features will be disabled.")

# MQTT Configuration
MQTT_BROKER = os.getenv("MQTT_BROKER", "broker.hivemq.com")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_KEEPALIVE = int(os.getenv("MQTT_KEEPALIVE", "60"))
MQTT_CLIENT_ID = os.getenv("MQTT_CLIENT_ID", f"catiline_api_{secrets.token_hex(8)}")

# MQTT Topics
MQTT_TOPIC_DEVICE_COMMAND = "catiline/devices/{device_id}/command"
MQTT_TOPIC_DEVICE_RESPONSE = "catiline/devices/{device_id}/response"
MQTT_TOPIC_DEVICE_STATUS = "catiline/devices/+/status"
MQTT_TOPIC_DEVICE_RESPONSE_WILDCARD = "catiline/devices/+/response"

# Device Retry Configuration
MAX_RETRY_ATTEMPTS = int(os.getenv("MAX_RETRY_ATTEMPTS", "5"))
INITIAL_RETRY_DELAY_SECONDS = int(os.getenv("INITIAL_RETRY_DELAY_SECONDS", "30"))
MAX_RETRY_DELAY_SECONDS = int(os.getenv("MAX_RETRY_DELAY_SECONDS", "3600"))  # 1 hour
RETRY_BACKOFF_MULTIPLIER = float(os.getenv("RETRY_BACKOFF_MULTIPLIER", "2.0"))
DEVICE_OFFLINE_TIMEOUT_SECONDS = int(os.getenv("DEVICE_OFFLINE_TIMEOUT_SECONDS", "300"))  # 5 minutes

# Database setup - Aiven PostgreSQL
POSTGRES_URI = os.getenv("POSTGRES_URI")
DEBUG = os.getenv("DEBUG", "false").lower() == "true"

if not POSTGRES_URI:
    raise ValueError("POSTGRES_URI environment variable is required")

# Convert to asyncpg format and handle SSL parameters
DATABASE_URL = POSTGRES_URI.replace("postgresql://", "postgresql+asyncpg://")

# asyncpg uses 'ssl' instead of 'sslmode', convert sslmode=disable to ssl=false
if "sslmode=disable" in DATABASE_URL:
    DATABASE_URL = DATABASE_URL.replace("sslmode=disable", "ssl=false")

print(f"Using DATABASE_URL: {DATABASE_URL}")
engine = create_async_engine(DATABASE_URL, echo=DEBUG)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

# SQLAlchemy models
Base = declarative_base()

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    created_at = Column(TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationship to devices
    devices = relationship("Device", back_populates="owner")

class Device(Base):
    __tablename__ = "devices"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String, unique=True, index=True, nullable=False)  # User-provided device ID
    device_name = Column(String, nullable=False)
    address = Column(String, nullable=False)
    unique_identity = Column(String, unique=True, nullable=False)  # MAC address, serial number, etc.
    description = Column(String, nullable=False)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    status = Column(String, default="unknown")  # online, offline, unknown
    last_seen = Column(TIMESTAMP(timezone=True))  # Last time device was seen online
    created_at = Column(TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationship to user
    owner = relationship("User", back_populates="devices")

class GoogleDriveToken(Base):
    __tablename__ = "google_drive_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    access_token = Column(Text, nullable=False)
    refresh_token = Column(Text, nullable=False)
    expires_at = Column(TIMESTAMP(timezone=True), nullable=False)
    created_at = Column(TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationship to user
    user = relationship("User")

class Advertisement(Base):
    __tablename__ = "advertisements"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String, nullable=False)
    description = Column(Text)
    category = Column(String)
    tags = Column(Text)  # JSON string of tags
    google_drive_file_id = Column(String, nullable=False)
    public_share_link = Column(String, nullable=False)
    file_size = Column(Integer)  # in bytes
    duration = Column(String)  # video duration
    resolution = Column(String, default="8K")
    status = Column(String, default="active")  # active, inactive
    created_at = Column(TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationship to user
    user = relationship("User")

class MarketingCampaign(Base):
    __tablename__ = "marketing_campaigns"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)
    description = Column(Text)
    status = Column(String, default="draft")  # draft, active, paused, completed, failed
    start_date = Column(TIMESTAMP(timezone=True))
    end_date = Column(TIMESTAMP(timezone=True))
    created_at = Column(TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    user = relationship("User")
    campaign_advertisements = relationship("CampaignAdvertisement", back_populates="campaign")
    campaign_devices = relationship("CampaignDevice", back_populates="campaign")

class CampaignAdvertisement(Base):
    __tablename__ = "campaign_advertisements"

    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(Integer, ForeignKey("marketing_campaigns.id"), nullable=False)
    advertisement_id = Column(Integer, ForeignKey("advertisements.id"), nullable=False)
    play_type = Column(String, nullable=False)  # 'main' or 'scheduled'
    scheduled_start = Column(TIMESTAMP(timezone=True))
    scheduled_end = Column(TIMESTAMP(timezone=True))
    priority = Column(Integer, default=1)
    created_at = Column(TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc))

    # Relationships
    campaign = relationship("MarketingCampaign", back_populates="campaign_advertisements")
    advertisement = relationship("Advertisement")

class CampaignDevice(Base):
    __tablename__ = "campaign_devices"

    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(Integer, ForeignKey("marketing_campaigns.id"), nullable=False)
    device_id = Column(Integer, ForeignKey("devices.id"), nullable=False)
    deployment_status = Column(String, default="pending")  # pending, deployed, failed, acknowledged, retrying
    deployed_at = Column(TIMESTAMP(timezone=True))
    last_response = Column(Text)  # JSON string of last device response
    retry_count = Column(Integer, default=0)  # Number of retry attempts
    last_retry_at = Column(TIMESTAMP(timezone=True))  # Last retry attempt timestamp
    next_retry_at = Column(TIMESTAMP(timezone=True))  # Next scheduled retry timestamp
    created_at = Column(TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    campaign = relationship("MarketingCampaign", back_populates="campaign_devices")
    device = relationship("Device")

class DeviceTag(Base):
    __tablename__ = "device_tags"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, ForeignKey("devices.id"), nullable=False)
    tag_name = Column(String, nullable=False)
    tag_value = Column(String, nullable=False)
    created_at = Column(TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc))

    # Relationship
    device = relationship("Device")

class DeviceResponse(Base):
    __tablename__ = "device_responses"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, ForeignKey("devices.id"), nullable=False)
    command_type = Column(String, nullable=False)  # scheduled, main, delete, reload, status
    response_data = Column(Text, nullable=False)  # JSON string
    campaign_id = Column(Integer, ForeignKey("marketing_campaigns.id"))  # Optional link to campaign
    timestamp = Column(TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc))

    # Relationships
    device = relationship("Device")
    campaign = relationship("MarketingCampaign")

# Pydantic models
class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserRegister(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class UserResponse(BaseModel):
    id: int
    email: str
    created_at: datetime

# Device Pydantic models
class DeviceCreate(BaseModel):
    device_id: str
    device_name: str
    address: str
    unique_identity: str
    description: str

class DeviceResponseSchema(BaseModel):
    id: int
    device_id: str
    device_name: str
    address: str
    unique_identity: str
    description: str
    owner_id: int
    created_at: datetime
    updated_at: datetime

class DeviceUpdate(BaseModel):
    device_name: Optional[str] = None
    address: Optional[str] = None
    description: Optional[str] = None

# Google Drive and Advertisement Pydantic models
class GoogleOAuthURL(BaseModel):
    auth_url: str
    state: str

class GoogleOAuthCallback(BaseModel):
    code: str
    state: str

class AdvertisementCreate(BaseModel):
    title: str
    description: Optional[str] = None
    category: Optional[str] = None
    tags: Optional[str] = None

class AdvertisementResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    category: Optional[str]
    tags: Optional[str]
    google_drive_file_id: str
    public_share_link: str
    file_size: Optional[int]
    duration: Optional[str]
    resolution: str
    status: str
    created_at: datetime
    updated_at: datetime

class UploadResponse(BaseModel):
    message: str
    advertisement: AdvertisementResponse
    public_link: str

# MQTT Command Models
class BookedSlot(BaseModel):
    StartDate: str  # Format: "2025-08-15"
    StartTime: str  # Format: "14:30"
    StopDate: Optional[str] = None  # Format: "2025-08-16"
    StopTime: Optional[str] = None  # Format: "09:15"

class ScheduledCommand(BaseModel):
    Action: str = "Scheduled"
    ContentType: str  # "video/mp4" or "application/pdf"
    AdUrl: str
    AdName: str
    BookedSlots: list[BookedSlot]

class MainCommand(BaseModel):
    Action: str = "main"
    ContentType: str  # "video/mp4" or "application/pdf"
    AdUrl: str
    FileName: str

class DeleteCommand(BaseModel):
    Action: str = "Delete"
    AdFileName: str

class ReloadCommand(BaseModel):
    Action: str = "Reload"

class DeviceStatusCommand(BaseModel):
    Action: str = "DeviceStatus"

# Device Response Models
class AcknowledgeScheduledResponse(BaseModel):
    Action: str = "AcknowledgeScheduled"
    ContentType: str
    FileName: str
    Status: str  # "Downloaded" or "notDownloaded"

class AcknowledgeMainResponse(BaseModel):
    Action: str = "AcknowledgeMain"
    ContentType: str
    FileName: str
    Status: str  # "Downloaded"

class AcknowledgeDeleteResponse(BaseModel):
    Action: str = "AcknowledgeDelete"
    AdFileName: str
    Status: str  # "Deleted" or "NotDeleted"

class FileList(BaseModel):
    Main: list[str]
    Schedule: list[str]

class ReloadResponse(BaseModel):
    AllFiles: FileList

class DeviceInfo(BaseModel):
    Uptime: str

class CPU(BaseModel):
    UsagePercent: float
    TemperatureC: float

class Memory(BaseModel):
    TotalMB: int
    UsedMB: int
    FreeMB: int
    UsagePercent: float

class Storage(BaseModel):
    TotalGB: int
    UsedGB: float
    FreeGB: float
    UsagePercent: float

class NetworkInterface(BaseModel):
    Interface: str
    IPAddress: str
    MACAddress: Optional[str] = None
    Status: Optional[str] = None

class GPU(BaseModel):
    TemperatureC: float
    MemoryTotalMB: int
    MemoryUsedMB: int

class USBDevice(BaseModel):
    ID: str
    Name: str

class Peripherals(BaseModel):
    Keyboard: bool
    Mouse: bool
    DisplayConnected: bool

class DeviceStatusResponse(BaseModel):
    Action: str = "DeviceStatus"
    DeviceInfo: DeviceInfo
    CPU: CPU
    Memory: Memory
    Storage: list[Storage]
    Network: list[NetworkInterface]
    GPU: GPU
    USBDevices: list[USBDevice]
    Peripherals: Peripherals

# Marketing Campaign Pydantic Models
class CampaignCreate(BaseModel):
    name: str
    description: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

class CampaignUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

class CampaignResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    status: str
    start_date: Optional[datetime]
    end_date: Optional[datetime]
    created_at: datetime
    updated_at: datetime

class DeviceSelectionCriteria(BaseModel):
    device_ids: List[int] = []
    tag_filters: Dict[str, str] = {}  # {"location": "store1", "type": "display"}
    include_all: bool = False

class CampaignAdvertisementLink(BaseModel):
    advertisement_id: int
    play_type: str  # 'main' or 'scheduled'
    scheduled_start: Optional[datetime] = None
    scheduled_end: Optional[datetime] = None
    priority: int = 1

class CampaignDeploymentRequest(BaseModel):
    campaign_id: int
    device_selection: DeviceSelectionCriteria
    advertisements: List[CampaignAdvertisementLink]
    force_redeploy: bool = False

class DeviceTagCreate(BaseModel):
    tag_name: str
    tag_value: str

class DeviceTagResponse(BaseModel):
    id: int
    device_id: int
    tag_name: str
    tag_value: str
    created_at: datetime

class CampaignDeviceStatus(BaseModel):
    device_id: int
    device_name: str
    deployment_status: str
    deployed_at: Optional[datetime]
    last_response: Optional[str]

class CampaignDetailResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    status: str
    start_date: Optional[datetime]
    end_date: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    advertisements: List[Dict[str, Any]] = []
    devices: List[CampaignDeviceStatus] = []
    deployment_stats: Dict[str, int] = {}

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

# Utility functions
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def create_refresh_token(data: dict):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

# Device Retry Helper Functions
def calculate_next_retry_time(retry_count: int) -> datetime:
    """Calculate the next retry time using exponential backoff"""
    delay_seconds = min(
        INITIAL_RETRY_DELAY_SECONDS * (RETRY_BACKOFF_MULTIPLIER ** retry_count),
        MAX_RETRY_DELAY_SECONDS
    )
    return datetime.now(timezone.utc) + timedelta(seconds=delay_seconds)

def should_retry_deployment(retry_count: int, deployment_status: str) -> bool:
    """Determine if a deployment should be retried"""
    if retry_count >= MAX_RETRY_ATTEMPTS:
        return False

    # Only retry pending or failed deployments
    return deployment_status in ["pending", "failed", "retrying"]

def is_device_recently_online(last_seen: Optional[datetime]) -> bool:
    """Check if device was recently online (within timeout period)"""
    if not last_seen:
        return False

    timeout_threshold = datetime.now(timezone.utc) - timedelta(seconds=DEVICE_OFFLINE_TIMEOUT_SECONDS)
    return last_seen > timeout_threshold

# MQTT Service Class
class MQTTService:
    def __init__(self):
        self.client = None
        self.connected = False
        self.logger = logging.getLogger(__name__)

    async def connect(self):
        """Connect to MQTT broker"""
        try:
            self.client = mqtt.Client(client_id=MQTT_CLIENT_ID, protocol=mqtt.MQTTv311)
            self.client.on_connect = self._on_connect
            self.client.on_disconnect = self._on_disconnect
            self.client.on_message = self._on_message
            self.client.on_publish = self._on_publish

            # Set connection timeout
            self.client.socket_timeout = 10

            self.logger.info(f"Attempting to connect to MQTT broker {MQTT_BROKER}:{MQTT_PORT}")

            # Connect to broker (non-blocking)
            result = self.client.connect_async(MQTT_BROKER, MQTT_PORT, MQTT_KEEPALIVE)
            self.client.loop_start()

            # Wait for connection with timeout
            max_wait = 10  # seconds
            wait_time = 0
            while not self.connected and wait_time < max_wait:
                await asyncio.sleep(0.5)
                wait_time += 0.5

            if self.connected:
                self.logger.info(f"Successfully connected to MQTT broker {MQTT_BROKER}:{MQTT_PORT}")
                # Subscribe to device status updates and responses
                self.client.subscribe(MQTT_TOPIC_DEVICE_STATUS)
                self.client.subscribe(MQTT_TOPIC_DEVICE_RESPONSE_WILDCARD)
                self.logger.info("Subscribed to device topics")
                return True
            else:
                self.logger.error(f"Failed to connect to MQTT broker {MQTT_BROKER}:{MQTT_PORT} within {max_wait} seconds")
                return False

        except Exception as e:
            self.logger.error(f"MQTT connection error: {e}")
            return False

    def _on_connect(self, client, userdata, flags, rc):
        """Callback for when the client receives a CONNACK response from the server"""
        if rc == 0:
            self.connected = True
            self.logger.info("MQTT client connected successfully")
        else:
            self.connected = False
            error_messages = {
                1: "Connection refused - incorrect protocol version",
                2: "Connection refused - invalid client identifier",
                3: "Connection refused - server unavailable",
                4: "Connection refused - bad username or password",
                5: "Connection refused - not authorised"
            }
            error_msg = error_messages.get(rc, f"Unknown error code {rc}")
            self.logger.error(f"MQTT connection failed: {error_msg}")

    def _on_disconnect(self, client, userdata, rc):
        """Callback for when the client disconnects from the server"""
        self.connected = False
        self.logger.info("MQTT client disconnected")

    def _on_message(self, client, userdata, msg):
        """Callback for when a PUBLISH message is received from the server"""
        try:
            topic = msg.topic
            payload = msg.payload.decode('utf-8')
            self.logger.info(f"Received MQTT message on topic {topic}: {payload}")

            # Handle device status updates
            if topic.startswith("catiline/devices/") and topic.endswith("/status"):
                device_id = topic.split("/")[2]
                self._handle_device_status(device_id, payload)

            # Handle device responses
            elif topic.startswith("catiline/devices/") and topic.endswith("/response"):
                device_id = topic.split("/")[2]
                self._handle_device_response(device_id, payload)

        except Exception as e:
            self.logger.error(f"Error processing MQTT message: {e}")

    def _on_publish(self, client, userdata, mid):
        """Callback for when a message is published"""
        self.logger.debug(f"Message published with mid: {mid}")

    def _handle_device_status(self, device_id: str, payload: str):
        """Handle device status updates"""
        try:
            status_data = json.loads(payload)
            self.logger.info(f"Device {device_id} status: {status_data}")

            # Handle device status update asynchronously
            import threading
            def run_async_handler():
                import asyncio
                try:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    loop.run_until_complete(self._handle_device_status_async(device_id, status_data))
                except Exception as e:
                    self.logger.error(f"Error in async device status handler: {e}")
                finally:
                    loop.close()

            thread = threading.Thread(target=run_async_handler)
            thread.daemon = True
            thread.start()

        except json.JSONDecodeError:
            self.logger.error(f"Invalid JSON in device status message: {payload}")

    async def _handle_device_status_async(self, device_id: str, status_data: dict):
        """Async handler for device status updates with database operations"""
        try:
            from sqlalchemy import select, update

            async with get_async_session() as db:
                # Find the device in database
                result = await db.execute(
                    select(Device).where(Device.device_id == device_id)
                )
                device = result.scalar_one_or_none()

                if not device:
                    self.logger.warning(f"Device {device_id} not found in database")
                    return

                # Extract status from the status data
                device_status = status_data.get("Status", "unknown").lower()
                current_time = datetime.now(timezone.utc)

                # Check if device was previously offline and is now online
                was_offline = device.status in ["offline", "unknown"] or not is_device_recently_online(device.last_seen)
                is_now_online = device_status == "online"

                # Update device status in database
                await db.execute(
                    update(Device)
                    .where(Device.id == device.id)
                    .values(
                        status=device_status,
                        last_seen=current_time,
                        updated_at=current_time
                    )
                )

                # If device just came back online, trigger retry logic
                if was_offline and is_now_online:
                    self.logger.info(f"Device {device_id} reconnected - checking for pending deployments")
                    await self._retry_pending_deployments(device.id, db)

                await db.commit()
                self.logger.info(f"Updated device {device_id} status to {device_status}")

        except Exception as e:
            self.logger.error(f"Error handling device status for {device_id}: {e}")

    async def _retry_pending_deployments(self, device_id: int, db: AsyncSession):
        """Retry pending campaign deployments for a reconnected device"""
        try:
            from sqlalchemy import select, and_

            # Find pending/failed deployments for this device
            result = await db.execute(
                select(CampaignDevice, MarketingCampaign)
                .join(MarketingCampaign, CampaignDevice.campaign_id == MarketingCampaign.id)
                .where(
                    and_(
                        CampaignDevice.device_id == device_id,
                        CampaignDevice.deployment_status.in_(["pending", "failed", "retrying"]),
                        MarketingCampaign.status == "active"  # Only retry for active campaigns
                    )
                )
            )

            pending_deployments = result.fetchall()

            if not pending_deployments:
                self.logger.info(f"No pending deployments found for device {device_id}")
                return

            self.logger.info(f"Found {len(pending_deployments)} pending deployments for device {device_id}")

            for campaign_device, campaign in pending_deployments:
                # Check if we should retry this deployment
                if not should_retry_deployment(campaign_device.retry_count, campaign_device.deployment_status):
                    self.logger.info(f"Skipping retry for campaign {campaign.id} - max retries exceeded")
                    continue

                # Update retry tracking
                next_retry_time = calculate_next_retry_time(campaign_device.retry_count)
                current_time = datetime.now(timezone.utc)

                # Update campaign device status
                await db.execute(
                    update(CampaignDevice)
                    .where(CampaignDevice.id == campaign_device.id)
                    .values(
                        deployment_status="retrying",
                        retry_count=campaign_device.retry_count + 1,
                        last_retry_at=current_time,
                        next_retry_at=next_retry_time,
                        updated_at=current_time
                    )
                )

                # Trigger the actual retry
                await self._execute_deployment_retry(campaign_device.id, campaign.id, device_id, db)

        except Exception as e:
            self.logger.error(f"Error retrying deployments for device {device_id}: {e}")

    async def _execute_deployment_retry(self, campaign_device_id: int, campaign_id: int, device_id: int, db: AsyncSession):
        """Execute the actual deployment retry for a specific campaign device"""
        try:
            from sqlalchemy import select

            # Get device info
            device_result = await db.execute(
                select(Device).where(Device.id == device_id)
            )
            device = device_result.scalar_one_or_none()

            if not device:
                self.logger.error(f"Device {device_id} not found for retry")
                return

            # Get campaign advertisements
            ads_result = await db.execute(
                select(CampaignAdvertisement, Advertisement)
                .join(Advertisement, CampaignAdvertisement.advertisement_id == Advertisement.id)
                .where(CampaignAdvertisement.campaign_id == campaign_id)
            )

            campaign_ads = ads_result.fetchall()

            if not campaign_ads:
                self.logger.warning(f"No advertisements found for campaign {campaign_id}")
                return

            # Convert to the format expected by send_campaign_commands_to_devices
            advertisements = []
            for campaign_ad, ad in campaign_ads:
                advertisements.append(CampaignAdvertisementLink(
                    advertisement_id=campaign_ad.advertisement_id,
                    play_type=campaign_ad.play_type,
                    scheduled_start=campaign_ad.scheduled_start,
                    scheduled_end=campaign_ad.scheduled_end,
                    priority=campaign_ad.priority
                ))

            # Retry sending commands to this specific device
            self.logger.info(f"Retrying deployment for campaign {campaign_id} to device {device.device_id}")
            deployment_results = await send_campaign_commands_to_devices(
                campaign_id, [device], advertisements, db
            )

            # Check if retry was successful
            if deployment_results and len(deployment_results) > 0:
                device_result = deployment_results[0]
                success = all(cmd.get("success", False) for cmd in device_result.get("commands", []))

                if success:
                    self.logger.info(f"Retry successful for campaign {campaign_id} to device {device.device_id}")
                else:
                    self.logger.warning(f"Retry failed for campaign {campaign_id} to device {device.device_id}")

        except Exception as e:
            self.logger.error(f"Error executing deployment retry: {e}")

    def _handle_device_response(self, device_id: str, payload: str):
        """Handle device command responses"""
        try:
            response_data = json.loads(payload)
            action = response_data.get("Action", "Unknown")
            self.logger.info(f"Device {device_id} response for action '{action}': {response_data}")

            # Store response in database using synchronous approach
            import threading

            def store_response():
                try:
                    # Create a new event loop for this thread
                    import asyncio
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)

                    # Create a new database session for this thread
                    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
                    from sqlalchemy.orm import sessionmaker

                    engine = create_async_engine(DATABASE_URL)
                    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

                    async def store_in_db():
                        async with async_session() as session:
                            await self._store_device_response_with_session(session, device_id, action, payload)

                    loop.run_until_complete(store_in_db())
                    loop.close()

                except Exception as e:
                    self.logger.error(f"Error storing device response: {e}")

            # Run in separate thread
            thread = threading.Thread(target=store_response)
            thread.daemon = True
            thread.start()

        except json.JSONDecodeError:
            self.logger.error(f"Invalid JSON in device response message: {payload}")
        except Exception as e:
            self.logger.error(f"Error handling device response: {e}")

    async def _store_device_response(self, device_id: str, command_type: str, response_data: str):
        """Store device response in database"""
        try:
            async with async_session() as db:
                await self._store_device_response_with_session(db, device_id, command_type, response_data)
        except Exception as e:
            self.logger.error(f"Error storing device response: {e}")

    async def _store_device_response_with_session(self, db, device_id: str, command_type: str, response_data: str):
        """Store device response in database with provided session"""
        from sqlalchemy import select, text

        # Find device by device_id
        result = await db.execute(select(Device).where(Device.device_id == device_id))
        device = result.scalar_one_or_none()

        if device:
            # Store response
            device_response = DeviceResponse(
                device_id=device.id,
                command_type=command_type.lower(),
                response_data=response_data
            )
            db.add(device_response)

            # Update campaign device status if this is an acknowledgment
            if command_type.startswith("Acknowledge"):
                # Update to acknowledged regardless of current status (pending, deployed, etc.)
                await db.execute(
                    text("UPDATE campaign_devices SET deployment_status = 'acknowledged', last_response = :response_data, deployed_at = NOW() WHERE device_id = :device_id"),
                    {"response_data": response_data, "device_id": device.id}
                )

            await db.commit()
            self.logger.info(f"Stored response for device {device_id}")
        else:
            self.logger.warning(f"Device {device_id} not found in database")

    async def send_scheduled_command(self, device_id: str, command: ScheduledCommand):
        """Send scheduled command to device"""
        return await self.send_device_command(device_id, command.dict())

    async def send_main_command(self, device_id: str, command: MainCommand):
        """Send main command to device"""
        return await self.send_device_command(device_id, command.dict())

    async def send_delete_command(self, device_id: str, command: DeleteCommand):
        """Send delete command to device"""
        return await self.send_device_command(device_id, command.dict())

    async def send_reload_command(self, device_id: str, command: ReloadCommand):
        """Send reload command to device"""
        return await self.send_device_command(device_id, command.dict())

    async def send_device_status_command(self, device_id: str, command: DeviceStatusCommand):
        """Send device status command to device"""
        return await self.send_device_command(device_id, command.dict())

    async def send_device_command(self, device_id: str, command: dict):
        """Send command to specific device"""
        if not self.connected:
            self.logger.warning("MQTT not connected, cannot send device command")
            return False

        try:
            topic = MQTT_TOPIC_DEVICE_COMMAND.format(device_id=device_id)
            message = json.dumps(command)
            result = self.client.publish(topic, message, qos=1)

            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                self.logger.info(f"Sent command to device {device_id}: {command}")
                return True
            else:
                self.logger.error(f"Failed to send command to device {device_id}, error code: {result.rc}")
                return False

        except Exception as e:
            self.logger.error(f"Error sending device command: {e}")
            return False

    async def disconnect(self):
        """Disconnect from MQTT broker"""
        if self.client:
            self.client.loop_stop()
            self.client.disconnect()
            self.connected = False
            self.logger.info("MQTT client disconnected")

    async def test_connection(self):
        """Test MQTT broker connectivity"""
        try:
            import socket

            # Test basic network connectivity
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            result = sock.connect_ex((MQTT_BROKER, MQTT_PORT))
            sock.close()

            if result == 0:
                self.logger.info(f"Network connectivity to {MQTT_BROKER}:{MQTT_PORT} is OK")
                return True
            else:
                self.logger.error(f"Cannot reach {MQTT_BROKER}:{MQTT_PORT} - network connectivity issue")
                return False

        except Exception as e:
            self.logger.error(f"Connection test failed: {e}")
            return False

    def is_connected(self):
        """Check if MQTT client is connected"""
        return self.connected and self.client and self.client.is_connected()

# Global MQTT service instance
mqtt_service = MQTTService()

async def get_db():
    async with async_session() as session:
        try:
            yield session
        finally:
            await session.close()

def get_async_session():
    """Get an async session context manager for direct use"""
    return async_session()

# Background task for scheduled retries
async def scheduled_retry_task():
    """Background task to handle scheduled retries"""
    import asyncio
    from sqlalchemy import select, and_

    logger = logging.getLogger(__name__)
    logger.info("Starting scheduled retry task")

    while True:
        try:
            async with get_async_session() as db:
                current_time = datetime.now(timezone.utc)

                # Find deployments that are due for retry
                result = await db.execute(
                    select(CampaignDevice, Device, MarketingCampaign)
                    .join(Device, CampaignDevice.device_id == Device.id)
                    .join(MarketingCampaign, CampaignDevice.campaign_id == MarketingCampaign.id)
                    .where(
                        and_(
                            CampaignDevice.deployment_status == "retrying",
                            CampaignDevice.next_retry_at <= current_time,
                            MarketingCampaign.status == "active",
                            Device.status == "online"  # Only retry if device is online
                        )
                    )
                )

                retry_deployments = result.fetchall()

                if retry_deployments:
                    logger.info(f"Processing {len(retry_deployments)} scheduled retries")

                    for campaign_device, device, campaign in retry_deployments:
                        try:
                            # Check if we should still retry
                            if not should_retry_deployment(campaign_device.retry_count, campaign_device.deployment_status):
                                # Mark as failed if max retries exceeded
                                await db.execute(
                                    update(CampaignDevice)
                                    .where(CampaignDevice.id == campaign_device.id)
                                    .values(
                                        deployment_status="failed",
                                        updated_at=current_time
                                    )
                                )
                                logger.info(f"Max retries exceeded for campaign {campaign.id} device {device.device_id}")
                                continue

                            # Execute retry using the MQTT service
                            await mqtt_service._execute_deployment_retry(
                                campaign_device.id, campaign.id, device.id, db
                            )

                        except Exception as e:
                            logger.error(f"Error in scheduled retry for campaign {campaign.id} device {device.device_id}: {e}")

                await db.commit()

        except Exception as e:
            logger.error(f"Error in scheduled retry task: {e}")

        # Wait 30 seconds before next check
        await asyncio.sleep(30)

# Global background task reference
retry_task = None

async def get_user_by_email(db: AsyncSession, email: str):
    from sqlalchemy import select
    result = await db.execute(select(User).filter(User.email == email))
    return result.scalar_one_or_none()

async def authenticate_user(db: AsyncSession, email: str, password: str):
    user = await get_user_by_email(db, email)
    if not user:
        return False
    if not verify_password(password, user.hashed_password):
        return False
    return user

async def create_user(db: AsyncSession, email: str, password: str):
    hashed_password = get_password_hash(password)
    db_user = User(email=email, hashed_password=hashed_password)
    db.add(db_user)
    try:
        await db.commit()
        await db.refresh(db_user)
        return db_user
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

# Google Drive utility functions
async def get_google_oauth_url(user_id: int) -> GoogleOAuthURL:
    """Generate Google OAuth URL for Drive access"""
    if not GOOGLE_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google OAuth not configured"
        )

    state = secrets.token_urlsafe(32)
    # Store state in session or database for verification

    params = {
        'client_id': GOOGLE_CLIENT_ID,
        'redirect_uri': GOOGLE_REDIRECT_URI,
        'scope': 'https://www.googleapis.com/auth/drive.file',
        'response_type': 'code',
        'access_type': 'offline',
        'prompt': 'consent',
        'state': state
    }

    auth_url = f"https://accounts.google.com/o/oauth2/auth?{urllib.parse.urlencode(params)}"

    return GoogleOAuthURL(auth_url=auth_url, state=state)

async def exchange_google_code_for_tokens(code: str, db: AsyncSession, user_id: int):
    """Exchange authorization code for access and refresh tokens"""
    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google OAuth not configured"
        )

    token_data = {
        'client_id': GOOGLE_CLIENT_ID,
        'client_secret': GOOGLE_CLIENT_SECRET,
        'code': code,
        'grant_type': 'authorization_code',
        'redirect_uri': GOOGLE_REDIRECT_URI,
    }

    async with httpx.AsyncClient() as client:
        response = await client.post(
            'https://oauth2.googleapis.com/token',
            data=token_data
        )

        if response.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to exchange code for tokens"
            )

        tokens = response.json()

        # Calculate expiry time
        expires_in = tokens.get('expires_in', 3600)
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=expires_in)

        # Store tokens in database
        from sqlalchemy import select
        result = await db.execute(select(GoogleDriveToken).where(GoogleDriveToken.user_id == user_id))
        existing_token = result.scalar_one_or_none()

        if existing_token:
            existing_token.access_token = tokens['access_token']
            existing_token.refresh_token = tokens.get('refresh_token', existing_token.refresh_token)
            existing_token.expires_at = expires_at
            existing_token.updated_at = datetime.now(timezone.utc)
        else:
            new_token = GoogleDriveToken(
                user_id=user_id,
                access_token=tokens['access_token'],
                refresh_token=tokens['refresh_token'],
                expires_at=expires_at
            )
            db.add(new_token)

        await db.commit()
        return tokens

async def get_valid_google_token(db: AsyncSession, user_id: int) -> str:
    """Get a valid Google access token, refreshing if necessary"""
    from sqlalchemy import select
    result = await db.execute(select(GoogleDriveToken).where(GoogleDriveToken.user_id == user_id))
    token_record = result.scalar_one_or_none()

    if not token_record:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google Drive access not authorized. Please authorize first."
        )

    # Check if token is expired
    if datetime.now(timezone.utc) >= token_record.expires_at:
        # Refresh token
        refresh_data = {
            'client_id': GOOGLE_CLIENT_ID,
            'client_secret': GOOGLE_CLIENT_SECRET,
            'refresh_token': token_record.refresh_token,
            'grant_type': 'refresh_token',
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(
                'https://oauth2.googleapis.com/token',
                data=refresh_data
            )

            if response.status_code != 200:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Failed to refresh Google token. Please re-authorize."
                )

            tokens = response.json()
            expires_in = tokens.get('expires_in', 3600)
            expires_at = datetime.now(timezone.utc) + timedelta(seconds=expires_in)

            token_record.access_token = tokens['access_token']
            token_record.expires_at = expires_at
            token_record.updated_at = datetime.now(timezone.utc)
            await db.commit()

    return token_record.access_token

async def upload_to_google_drive(file_content: bytes, filename: str, access_token: str) -> dict:
    """Upload file to Google Drive and make it publicly accessible with zero API quota for downloads"""

    # Upload file to a dedicated folder for better organization
    files = {
        'metadata': (None, json.dumps({
            'name': filename,
            'parents': [],  # Upload to root folder
            'description': 'Catiline IoT Advertisement Video - Public Access'
        }), 'application/json'),
        'media': (filename, io.BytesIO(file_content), 'video/*')
    }

    headers = {
        'Authorization': f'Bearer {access_token}'
    }

    async with httpx.AsyncClient(timeout=300.0) as client:  # 5 minute timeout for large files
        # Upload file
        response = await client.post(
            'https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart',
            files=files,
            headers=headers
        )

        if response.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to upload to Google Drive: {response.text}"
            )

        file_info = response.json()
        file_id = file_info['id']

        # Make file publicly accessible to ANYONE on the internet (no authentication needed)
        permission_data = {
            'role': 'reader',
            'type': 'anyone',
            'allowFileDiscovery': False  # Don't show in search results for privacy
        }

        permission_response = await client.post(
            f'https://www.googleapis.com/drive/v3/files/{file_id}/permissions',
            json=permission_data,
            headers=headers
        )

        if permission_response.status_code not in [200, 201]:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to make file public"
            )

        # Generate multiple access URLs for maximum compatibility
        direct_download_url = f"https://drive.google.com/uc?export=download&id={file_id}"

        # Alternative URLs for different use cases
        view_url = f"https://drive.google.com/file/d/{file_id}/view"
        embed_url = f"https://drive.google.com/file/d/{file_id}/preview"

        # Get file metadata for additional info
        file_details_response = await client.get(
            f'https://www.googleapis.com/drive/v3/files/{file_id}?fields=id,name,size,mimeType,webViewLink,webContentLink',
            headers=headers
        )

        if file_details_response.status_code == 200:
            file_details = file_details_response.json()
            # Use webContentLink if available (direct download link)
            if 'webContentLink' in file_details:
                direct_download_url = file_details['webContentLink']

        return {
            'file_id': file_id,
            'public_link': direct_download_url,  # Primary download URL for IoT devices
            'view_url': view_url,  # For human viewing
            'embed_url': embed_url,  # For embedding
            'file_info': file_info,
            'file_details': file_details if file_details_response.status_code == 200 else None
        }

# Marketing Campaign CRUD operations
async def create_campaign(db: AsyncSession, campaign_data: CampaignCreate, user_id: int):
    """Create a new marketing campaign"""
    db_campaign = MarketingCampaign(
        user_id=user_id,
        name=campaign_data.name,
        description=campaign_data.description,
        start_date=campaign_data.start_date,
        end_date=campaign_data.end_date
    )
    db.add(db_campaign)
    try:
        await db.commit()
        await db.refresh(db_campaign)
        return db_campaign
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to create campaign"
        )

async def get_user_campaigns(db: AsyncSession, user_id: int):
    """Get all campaigns for a user"""
    from sqlalchemy import select
    result = await db.execute(select(MarketingCampaign).where(MarketingCampaign.user_id == user_id).order_by(MarketingCampaign.created_at.desc()))
    return result.scalars().all()

async def get_campaign_by_id(db: AsyncSession, campaign_id: int, user_id: int):
    """Get campaign by ID for specific user"""
    from sqlalchemy import select
    result = await db.execute(select(MarketingCampaign).where(MarketingCampaign.id == campaign_id, MarketingCampaign.user_id == user_id))
    return result.scalar_one_or_none()

async def get_devices_by_selection_criteria(db: AsyncSession, criteria: DeviceSelectionCriteria, user_id: int):
    """Get devices based on selection criteria"""
    from sqlalchemy import select, and_

    if criteria.include_all:
        # Get all user devices
        result = await db.execute(select(Device).where(Device.owner_id == user_id))
        return result.scalars().all()

    selected_devices = []

    # Get devices by IDs
    if criteria.device_ids:
        result = await db.execute(
            select(Device).where(
                and_(Device.id.in_(criteria.device_ids), Device.owner_id == user_id)
            )
        )
        selected_devices.extend(result.scalars().all())

    # Get devices by tag filters
    if criteria.tag_filters:
        for tag_name, tag_value in criteria.tag_filters.items():
            result = await db.execute(
                select(Device).join(DeviceTag).where(
                    and_(
                        DeviceTag.tag_name == tag_name,
                        DeviceTag.tag_value == tag_value,
                        Device.owner_id == user_id
                    )
                )
            )
            tagged_devices = result.scalars().all()
            selected_devices.extend(tagged_devices)

    # Remove duplicates
    unique_devices = {device.id: device for device in selected_devices}
    return list(unique_devices.values())

async def deploy_campaign_to_devices(db: AsyncSession, campaign_id: int, devices: List[Device], advertisements: List[CampaignAdvertisementLink]):
    """Deploy campaign to selected devices"""
    from sqlalchemy import select

    # Clear existing campaign devices
    await db.execute(
        select(CampaignDevice).where(CampaignDevice.campaign_id == campaign_id)
    )

    # Add new campaign devices
    for device in devices:
        campaign_device = CampaignDevice(
            campaign_id=campaign_id,
            device_id=device.id,
            deployment_status="pending"
        )
        db.add(campaign_device)

    # Clear existing campaign advertisements
    await db.execute(
        select(CampaignAdvertisement).where(CampaignAdvertisement.campaign_id == campaign_id)
    )

    # Add new campaign advertisements
    for ad_link in advertisements:
        campaign_ad = CampaignAdvertisement(
            campaign_id=campaign_id,
            advertisement_id=ad_link.advertisement_id,
            play_type=ad_link.play_type,
            scheduled_start=ad_link.scheduled_start,
            scheduled_end=ad_link.scheduled_end,
            priority=ad_link.priority
        )
        db.add(campaign_ad)

    await db.commit()
    return True

async def send_campaign_commands_to_devices(campaign_id: int, devices: List[Device], advertisements: List[CampaignAdvertisementLink], db: AsyncSession):
    """Send MQTT commands to devices for campaign deployment"""
    from sqlalchemy import select

    deployment_results = []

    for device in devices:
        device_results = {"device_id": device.device_id, "device_name": device.device_name, "commands": []}

        for ad_link in advertisements:
            # Get advertisement details
            result = await db.execute(select(Advertisement).where(Advertisement.id == ad_link.advertisement_id))
            advertisement = result.scalar_one_or_none()

            if not advertisement:
                continue

            try:
                if ad_link.play_type == "scheduled":
                    # Create scheduled command
                    booked_slots = []
                    if ad_link.scheduled_start and ad_link.scheduled_end:
                        booked_slots.append({
                            "StartDate": ad_link.scheduled_start.strftime("%Y-%m-%d"),
                            "StartTime": ad_link.scheduled_start.strftime("%H:%M"),
                            "StopDate": ad_link.scheduled_end.strftime("%Y-%m-%d"),
                            "StopTime": ad_link.scheduled_end.strftime("%H:%M")
                        })

                    command = ScheduledCommand(
                        ContentType="video/mp4",
                        AdUrl=advertisement.public_share_link,
                        AdName=advertisement.title.replace(" ", "_").lower(),
                        BookedSlots=booked_slots
                    )

                    success = await mqtt_service.send_scheduled_command(device.device_id, command)

                elif ad_link.play_type == "main":
                    # Create main command
                    command = MainCommand(
                        ContentType="video/mp4",
                        AdUrl=advertisement.public_share_link,
                        FileName=advertisement.title.replace(" ", "_").lower()
                    )

                    success = await mqtt_service.send_main_command(device.device_id, command)

                device_results["commands"].append({
                    "advertisement_id": advertisement.id,
                    "advertisement_title": advertisement.title,
                    "play_type": ad_link.play_type,
                    "success": success,
                    "command_sent": command.dict() if success else None
                })

                # Update deployment status
                if success:
                    await db.execute(
                        f"UPDATE campaign_devices SET deployment_status = 'deployed', deployed_at = NOW() WHERE campaign_id = {campaign_id} AND device_id = {device.id}"
                    )
                else:
                    await db.execute(
                        f"UPDATE campaign_devices SET deployment_status = 'failed' WHERE campaign_id = {campaign_id} AND device_id = {device.id}"
                    )

            except Exception as e:
                device_results["commands"].append({
                    "advertisement_id": ad_link.advertisement_id,
                    "play_type": ad_link.play_type,
                    "success": False,
                    "error": str(e)
                })

        deployment_results.append(device_results)

    await db.commit()
    return deployment_results

# Device Tag Management
async def add_device_tag(db: AsyncSession, device_id: int, tag_data: DeviceTagCreate, user_id: int):
    """Add a tag to a device"""
    from sqlalchemy import select

    # Verify device ownership
    device = await get_device_by_id(db, device_id, user_id)
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )

    # Check if tag already exists
    result = await db.execute(
        select(DeviceTag).where(
            DeviceTag.device_id == device_id,
            DeviceTag.tag_name == tag_data.tag_name
        )
    )
    existing_tag = result.scalar_one_or_none()

    if existing_tag:
        # Update existing tag
        existing_tag.tag_value = tag_data.tag_value
        await db.commit()
        return existing_tag
    else:
        # Create new tag
        device_tag = DeviceTag(
            device_id=device_id,
            tag_name=tag_data.tag_name,
            tag_value=tag_data.tag_value
        )
        db.add(device_tag)
        await db.commit()
        await db.refresh(device_tag)
        return device_tag

async def get_device_tags(db: AsyncSession, device_id: int, user_id: int):
    """Get all tags for a device"""
    from sqlalchemy import select

    # Verify device ownership
    device = await get_device_by_id(db, device_id, user_id)
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )

    result = await db.execute(select(DeviceTag).where(DeviceTag.device_id == device_id))
    return result.scalars().all()

# Device CRUD operations
async def create_device(db: AsyncSession, device_data: DeviceCreate, owner_id: int):
    # Check if device_id already exists
    from sqlalchemy import select
    result = await db.execute(select(Device).where(Device.device_id == device_data.device_id))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Device ID already exists"
        )

    # Check if unique_identity already exists
    result = await db.execute(select(Device).where(Device.unique_identity == device_data.unique_identity))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Device with this unique identity already exists"
        )

    db_device = Device(
        device_id=device_data.device_id,
        device_name=device_data.device_name,
        address=device_data.address,
        unique_identity=device_data.unique_identity,
        description=device_data.description,
        owner_id=owner_id
    )
    db.add(db_device)
    try:
        await db.commit()
        await db.refresh(db_device)
        return db_device
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to create device"
        )

async def get_user_devices(db: AsyncSession, user_id: int):
    from sqlalchemy import select
    result = await db.execute(select(Device).where(Device.owner_id == user_id))
    return result.scalars().all()

async def get_device_by_id(db: AsyncSession, device_id: int, user_id: int):
    from sqlalchemy import select
    result = await db.execute(select(Device).where(Device.id == device_id, Device.owner_id == user_id))
    return result.scalar_one_or_none()

# API Configuration
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))

app = FastAPI(
    title="IoT Device Manager API",
    description="API for IoT Device Management Platform",
    debug=DEBUG
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    # Initialize MQTT connection
    print(f"Initializing MQTT connection to {MQTT_BROKER}:{MQTT_PORT}...")

    # Test network connectivity first
    network_ok = await mqtt_service.test_connection()
    if not network_ok:
        print(f"❌ Network connectivity test failed for {MQTT_BROKER}:{MQTT_PORT}")
        print("   - Check your internet connection")
        print("   - Verify firewall settings allow outbound connections on port 1883")
        print("   - Try using a different MQTT broker")
    else:
        print(f"✅ Network connectivity to {MQTT_BROKER}:{MQTT_PORT} is OK")

        # Attempt MQTT connection
        mqtt_connected = await mqtt_service.connect()
        if mqtt_connected:
            print(f"✅ MQTT service connected successfully to {MQTT_BROKER}:{MQTT_PORT}")
        else:
            print(f"❌ Failed to establish MQTT connection to {MQTT_BROKER}:{MQTT_PORT}")
            print("   - The broker might be temporarily unavailable")
            print("   - Try using a different MQTT broker (e.g., test.mosquitto.org)")
            print("   - MQTT functionality will be disabled until connection is restored")

    # Sleep for 10 seconds to ensure PostgreSQL database is fully ready
    print("⏳ Waiting 10 seconds for PostgreSQL database to be fully ready...")
    await asyncio.sleep(10)
    print("✅ Sleep completed, proceeding with database operations")

    # Create tables with retry logic
    max_retries = 5
    for attempt in range(max_retries):
        try:
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
            print("✅ Database tables created successfully")
            break
        except Exception as e:
            if attempt < max_retries - 1:
                print(f"⚠️ Database connection attempt {attempt + 1} failed: {e}")
                print("⏳ Retrying in 5 seconds...")
                await asyncio.sleep(5)
            else:
                print(f"❌ Failed to create database tables after {max_retries} attempts: {e}")
                raise

    # Create a test user if it doesn't exist
    async with async_session() as db:
        existing_user = await get_user_by_email(db, "admin@iotdevices.com")
        if not existing_user:
            await create_user(db, "admin@iotdevices.com", "iotadmin123")
            print("Created test user: admin@iotdevices.com / iotadmin123")

    # Start background retry task
    global retry_task
    retry_task = asyncio.create_task(scheduled_retry_task())
    print("✅ Started background retry task for device reconnections")

@app.on_event("shutdown")
async def shutdown_event():
    # Cancel background retry task
    global retry_task
    if retry_task:
        retry_task.cancel()
        try:
            await retry_task
        except asyncio.CancelledError:
            pass
        print("Background retry task cancelled")

    # Disconnect MQTT service
    await mqtt_service.disconnect()
    print("MQTT service disconnected")

@app.get("/")
async def read_root():
    return {"message": "IoT Device Manager API is running"}

@app.get("/health")
async def health_check():
    """Comprehensive health check endpoint"""
    health_status = {
        "status": "healthy",
        "service": "Catiline IoT Platform API",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "components": {
            "database": "unknown",
            "mqtt": "disconnected"
        }
    }
    
    # Check database connection
    try:
        async with get_async_session() as db:
            from sqlalchemy import text
            await db.execute(text("SELECT 1"))
            health_status["components"]["database"] = "connected"
    except Exception as e:
        health_status["components"]["database"] = f"error: {str(e)}"
        health_status["status"] = "degraded"
    
    # Check MQTT connection
    if mqtt_service.is_connected():
        health_status["components"]["mqtt"] = "connected"
    else:
        health_status["components"]["mqtt"] = "disconnected"
        health_status["status"] = "degraded"
    
    return health_status

@app.post("/auth/register", response_model=UserResponse)
async def register(user_data: UserRegister, db: AsyncSession = Depends(get_db)):
    # Check if user already exists
    existing_user = await get_user_by_email(db, user_data.email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    user = await create_user(db, user_data.email, user_data.password)
    return UserResponse(
        id=user.id,
        email=user.email,
        created_at=user.created_at
    )

@app.post("/auth/login", response_model=Token)
async def login(user_credentials: UserLogin, db: AsyncSession = Depends(get_db)):
    user = await authenticate_user(db, user_credentials.email, user_credentials.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid email or password"
        )

    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    refresh_token = create_refresh_token(data={"sub": user.email})

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security), db: AsyncSession = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = await get_user_by_email(db, email)
    if user is None:
        raise credentials_exception
    return user

@app.get("/auth/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        created_at=current_user.created_at
    )

# Device endpoints
@app.post("/devices", response_model=DeviceResponseSchema)
async def add_device(
    device_data: DeviceCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Add a new device for the authenticated user"""
    device = await create_device(db, device_data, current_user.id)
    return DeviceResponseSchema(
        id=device.id,
        device_id=device.device_id,
        device_name=device.device_name,
        address=device.address,
        unique_identity=device.unique_identity,
        description=device.description,
        owner_id=device.owner_id,
        created_at=device.created_at,
        updated_at=device.updated_at
    )

@app.get("/devices", response_model=list[DeviceResponseSchema])
async def get_devices(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all devices for the authenticated user"""
    devices = await get_user_devices(db, current_user.id)
    return [
        DeviceResponseSchema(
            id=device.id,
            device_id=device.device_id,
            device_name=device.device_name,
            address=device.address,
            unique_identity=device.unique_identity,
            description=device.description,
            owner_id=device.owner_id,
            created_at=device.created_at,
            updated_at=device.updated_at
        )
        for device in devices
    ]

@app.get("/devices/{device_id}", response_model=DeviceResponseSchema)
async def get_device(
    device_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get a specific device by ID for the authenticated user"""
    device = await get_device_by_id(db, device_id, current_user.id)
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )

    return DeviceResponseSchema(
        id=device.id,
        device_id=device.device_id,
        device_name=device.device_name,
        address=device.address,
        unique_identity=device.unique_identity,
        description=device.description,
        owner_id=device.owner_id,
        created_at=device.created_at,
        updated_at=device.updated_at
    )

@app.put("/devices/{device_id}", response_model=DeviceResponseSchema)
async def update_device(
    device_id: int,
    device_update: DeviceUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update a device for the authenticated user"""
    device = await get_device_by_id(db, device_id, current_user.id)
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )

    # Update only provided fields
    if device_update.device_name is not None:
        device.device_name = device_update.device_name
    if device_update.address is not None:
        device.address = device_update.address
    if device_update.description is not None:
        device.description = device_update.description

    device.updated_at = datetime.now(timezone.utc)

    try:
        await db.commit()
        await db.refresh(device)
        return DeviceResponseSchema(
            id=device.id,
            device_id=device.device_id,
            device_name=device.device_name,
            address=device.address,
            unique_identity=device.unique_identity,
            description=device.description,
            owner_id=device.owner_id,
            created_at=device.created_at,
            updated_at=device.updated_at
        )
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to update device"
        )

@app.delete("/devices/{device_id}")
async def delete_device(
    device_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a device for the authenticated user"""
    device = await get_device_by_id(db, device_id, current_user.id)
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )

    try:
        await db.delete(device)
        await db.commit()
        return {"message": "Device deleted successfully"}
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to delete device"
        )

# Google Drive and Advertisement endpoints
@app.get("/google/auth-url", response_model=GoogleOAuthURL)
async def get_google_auth_url(current_user: User = Depends(get_current_user)):
    """Get Google OAuth URL for Drive access"""
    return await get_google_oauth_url(current_user.id)

@app.post("/google/callback")
async def google_oauth_callback(
    callback_data: GoogleOAuthCallback,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Handle Google OAuth callback"""
    try:
        tokens = await exchange_google_code_for_tokens(callback_data.code, db, current_user.id)
        return {"message": "Google Drive access authorized successfully"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to authorize Google Drive access: {str(e)}"
        )

@app.post("/advertisements/upload", response_model=UploadResponse)
async def upload_advertisement(
    file: UploadFile = File(...),
    title: str = Form(...),
    description: str = Form(None),
    category: str = Form(None),
    tags: str = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Upload advertisement video to Google Drive"""

    # Validate file type
    if not file.content_type or not file.content_type.startswith('video/'):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only video files are allowed"
        )

    # Validate file size (max 10GB)
    max_size = 10 * 1024 * 1024 * 1024  # 10GB
    file_content = await file.read()
    if len(file_content) > max_size:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size must be less than 10GB"
        )

    try:
        # Get valid Google access token
        access_token = await get_valid_google_token(db, current_user.id)

        # Upload to Google Drive
        drive_result = await upload_to_google_drive(file_content, file.filename, access_token)

        # Create advertisement record
        advertisement = Advertisement(
            user_id=current_user.id,
            title=title,
            description=description,
            category=category,
            tags=tags,
            google_drive_file_id=drive_result['file_id'],
            public_share_link=drive_result['public_link'],
            file_size=len(file_content),
            status="active"
        )

        db.add(advertisement)
        await db.commit()
        await db.refresh(advertisement)

        return UploadResponse(
            message="Advertisement uploaded successfully",
            advertisement=AdvertisementResponse(
                id=advertisement.id,
                title=advertisement.title,
                description=advertisement.description,
                category=advertisement.category,
                tags=advertisement.tags,
                google_drive_file_id=advertisement.google_drive_file_id,
                public_share_link=advertisement.public_share_link,
                file_size=advertisement.file_size,
                duration=advertisement.duration,
                resolution=advertisement.resolution,
                status=advertisement.status,
                created_at=advertisement.created_at,
                updated_at=advertisement.updated_at
            ),
            public_link=drive_result['public_link']
        )

    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload advertisement: {str(e)}"
        )

@app.get("/advertisements", response_model=list[AdvertisementResponse])
async def get_advertisements(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all advertisements for the authenticated user"""
    from sqlalchemy import select
    result = await db.execute(
        select(Advertisement).where(Advertisement.user_id == current_user.id).order_by(Advertisement.created_at.desc())
    )
    advertisements = result.scalars().all()

    return [
        AdvertisementResponse(
            id=ad.id,
            title=ad.title,
            description=ad.description,
            category=ad.category,
            tags=ad.tags,
            google_drive_file_id=ad.google_drive_file_id,
            public_share_link=ad.public_share_link,
            file_size=ad.file_size,
            duration=ad.duration,
            resolution=ad.resolution,
            status=ad.status,
            created_at=ad.created_at,
            updated_at=ad.updated_at
        )
        for ad in advertisements
    ]

@app.delete("/advertisements/{ad_id}")
async def delete_advertisement(
    ad_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete an advertisement"""
    from sqlalchemy import select
    result = await db.execute(
        select(Advertisement).where(
            Advertisement.id == ad_id,
            Advertisement.user_id == current_user.id
        )
    )
    advertisement = result.scalar_one_or_none()

    if not advertisement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Advertisement not found"
        )

    try:
        # First, delete all campaign_advertisements references
        from sqlalchemy import select, delete

        # Delete campaign advertisement links
        campaign_ad_delete = delete(CampaignAdvertisement).where(
            CampaignAdvertisement.advertisement_id == ad_id
        )
        await db.execute(campaign_ad_delete)

        # Now delete the advertisement itself
        await db.delete(advertisement)
        await db.commit()

        # Optionally delete from Google Drive as well
        # This would require additional API call to Google Drive
        # For now, we'll just delete from our database

        return {"message": "Advertisement deleted successfully"}
    except Exception as e:
        await db.rollback()
        # Log the actual error for debugging
        import logging
        logging.error(f"Error deleting advertisement {ad_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to delete advertisement: {str(e)}"
        )

# IoT Device Endpoints (No Authentication Required)
@app.get("/public/advertisements")
async def get_public_advertisements(db: AsyncSession = Depends(get_db)):
    """Get all active advertisements for IoT devices - NO AUTHENTICATION REQUIRED"""
    from sqlalchemy import select
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc)

    # Get only active advertisements that are currently scheduled
    result = await db.execute(
        select(Advertisement).where(
            Advertisement.status == "active",
            # Only include ads that are currently active based on schedule
            (Advertisement.scheduled_start.is_(None)) | (Advertisement.scheduled_start <= now),
            (Advertisement.scheduled_end.is_(None)) | (Advertisement.scheduled_end >= now)
        ).order_by(Advertisement.priority.desc(), Advertisement.created_at.desc())
    )
    advertisements = result.scalars().all()

    # Return minimal data needed by IoT devices
    return [
        {
            "id": ad.id,
            "title": ad.title,
            "download_url": ad.public_share_link,  # Direct download URL - NO API QUOTA USED!
            "file_size": ad.file_size,
            "duration": ad.duration,
            "resolution": ad.resolution,
            "priority": ad.priority,
            "category": ad.category,
            "scheduled_end": ad.scheduled_end.isoformat() if ad.scheduled_end else None
        }
        for ad in advertisements
    ]

@app.get("/public/advertisements/{ad_id}/download")
async def get_advertisement_download_url(ad_id: int, db: AsyncSession = Depends(get_db)):
    """Get direct download URL for a specific advertisement - NO AUTHENTICATION REQUIRED"""
    from sqlalchemy import select

    result = await db.execute(
        select(Advertisement).where(
            Advertisement.id == ad_id,
            Advertisement.status == "active"
        )
    )
    advertisement = result.scalar_one_or_none()

    if not advertisement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Advertisement not found or not active"
        )

    # Return direct Google Drive download URL - IoT devices can use this directly
    return {
        "id": advertisement.id,
        "title": advertisement.title,
        "download_url": advertisement.public_share_link,  # NO API QUOTA USED FOR DOWNLOADS!
        "file_size": advertisement.file_size,
        "duration": advertisement.duration,
        "resolution": advertisement.resolution,
        "instructions": {
            "method": "GET",
            "url": advertisement.public_share_link,
            "headers": {},  # No authentication headers needed!
            "note": "Direct HTTP download - no API quota consumed"
        }
    }

@app.get("/public/health")
async def public_health_check():
    """Health check endpoint for IoT devices"""
    return {
        "status": "healthy",
        "service": "Catiline Advertisement API",
        "quota_usage": "Zero API quota used for downloads",
        "mqtt_connected": mqtt_service.connected,
        "mqtt_broker": f"{MQTT_BROKER}:{MQTT_PORT}",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

# MQTT Management Endpoints
@app.get("/mqtt/status")
async def get_mqtt_status(current_user: User = Depends(get_current_user)):
    """Get MQTT connection status"""
    return {
        "connected": mqtt_service.connected,
        "broker": MQTT_BROKER,
        "port": MQTT_PORT,
        "client_id": MQTT_CLIENT_ID,
        "topics": {
            "device_status": MQTT_TOPIC_DEVICE_STATUS,
            "device_command_template": MQTT_TOPIC_DEVICE_COMMAND,
            "device_response_template": MQTT_TOPIC_DEVICE_RESPONSE,
            "device_response_wildcard": MQTT_TOPIC_DEVICE_RESPONSE_WILDCARD
        }
    }

@app.post("/mqtt/reconnect")
async def reconnect_mqtt(current_user: User = Depends(get_current_user)):
    """Reconnect to MQTT broker"""
    try:
        await mqtt_service.disconnect()
        await asyncio.sleep(1)
        connected = await mqtt_service.connect()

        return {
            "success": connected,
            "message": "MQTT reconnected successfully" if connected else "Failed to reconnect to MQTT broker",
            "broker": f"{MQTT_BROKER}:{MQTT_PORT}"
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to reconnect MQTT: {str(e)}"
        )

async def verify_device_ownership(device_id: str, user_id: int, db: AsyncSession):
    """Verify that device belongs to user"""
    from sqlalchemy import select
    result = await db.execute(select(Device).where(Device.device_id == device_id, Device.owner_id == user_id))
    device = result.scalar_one_or_none()

    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found or not owned by user"
        )
    return device

@app.post("/devices/{device_id}/scheduled")
async def send_scheduled_command(
    device_id: str,
    command: ScheduledCommand,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Send scheduled content command to device"""
    device = await verify_device_ownership(device_id, current_user.id, db)

    success = await mqtt_service.send_scheduled_command(device_id, command)

    if success:
        return {
            "message": f"Scheduled command sent to device {device_id}",
            "device_name": device.device_name,
            "command": command.dict(),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send scheduled command to device"
        )

@app.post("/devices/{device_id}/main")
async def send_main_command(
    device_id: str,
    command: MainCommand,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Send main content command to device"""
    device = await verify_device_ownership(device_id, current_user.id, db)

    success = await mqtt_service.send_main_command(device_id, command)

    if success:
        return {
            "message": f"Main command sent to device {device_id}",
            "device_name": device.device_name,
            "command": command.dict(),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send main command to device"
        )

@app.post("/devices/{device_id}/delete")
async def send_delete_command(
    device_id: str,
    command: DeleteCommand,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Send delete command to device"""
    device = await verify_device_ownership(device_id, current_user.id, db)

    success = await mqtt_service.send_delete_command(device_id, command)

    if success:
        return {
            "message": f"Delete command sent to device {device_id}",
            "device_name": device.device_name,
            "command": command.dict(),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send delete command to device"
        )

@app.post("/devices/{device_id}/reload")
async def send_reload_command(
    device_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Send reload command to device"""
    device = await verify_device_ownership(device_id, current_user.id, db)

    command = ReloadCommand()
    success = await mqtt_service.send_reload_command(device_id, command)

    if success:
        return {
            "message": f"Reload command sent to device {device_id}",
            "device_name": device.device_name,
            "command": command.dict(),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send reload command to device"
        )

@app.post("/devices/{device_id}/status")
async def request_device_status(
    device_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Request device status"""
    device = await verify_device_ownership(device_id, current_user.id, db)

    command = DeviceStatusCommand()
    success = await mqtt_service.send_device_status_command(device_id, command)

    if success:
        return {
            "message": f"Device status request sent to device {device_id}",
            "device_name": device.device_name,
            "command": command.dict(),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to request device status"
        )

# Marketing Campaign Endpoints
@app.post("/campaigns", response_model=CampaignResponse)
async def create_marketing_campaign(
    campaign_data: CampaignCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new marketing campaign"""
    campaign = await create_campaign(db, campaign_data, current_user.id)
    return CampaignResponse(
        id=campaign.id,
        name=campaign.name,
        description=campaign.description,
        status=campaign.status,
        start_date=campaign.start_date,
        end_date=campaign.end_date,
        created_at=campaign.created_at,
        updated_at=campaign.updated_at
    )

@app.get("/campaigns", response_model=List[CampaignResponse])
async def get_campaigns(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all campaigns for the authenticated user"""
    campaigns = await get_user_campaigns(db, current_user.id)
    return [
        CampaignResponse(
            id=campaign.id,
            name=campaign.name,
            description=campaign.description,
            status=campaign.status,
            start_date=campaign.start_date,
            end_date=campaign.end_date,
            created_at=campaign.created_at,
            updated_at=campaign.updated_at
        )
        for campaign in campaigns
    ]

@app.get("/campaigns/{campaign_id}", response_model=CampaignDetailResponse)
async def get_campaign_details(
    campaign_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get detailed campaign information including devices and advertisements"""
    from sqlalchemy import select

    campaign = await get_campaign_by_id(db, campaign_id, current_user.id)
    if not campaign:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Campaign not found"
        )

    # Get campaign advertisements
    ad_result = await db.execute(
        select(CampaignAdvertisement, Advertisement).join(Advertisement).where(
            CampaignAdvertisement.campaign_id == campaign_id
        )
    )
    campaign_ads = ad_result.all()

    # Get campaign devices
    device_result = await db.execute(
        select(CampaignDevice, Device).join(Device).where(
            CampaignDevice.campaign_id == campaign_id
        )
    )
    campaign_devices = device_result.all()

    # Build response
    advertisements = []
    for camp_ad, ad in campaign_ads:
        advertisements.append({
            "id": ad.id,
            "title": ad.title,
            "play_type": camp_ad.play_type,
            "scheduled_start": camp_ad.scheduled_start,
            "scheduled_end": camp_ad.scheduled_end,
            "priority": camp_ad.priority
        })

    devices = []
    deployment_stats = {"pending": 0, "deployed": 0, "failed": 0, "acknowledged": 0}
    for camp_device, device in campaign_devices:
        devices.append(CampaignDeviceStatus(
            device_id=device.id,
            device_name=device.device_name,
            deployment_status=camp_device.deployment_status,
            deployed_at=camp_device.deployed_at,
            last_response=camp_device.last_response
        ))
        deployment_stats[camp_device.deployment_status] = deployment_stats.get(camp_device.deployment_status, 0) + 1

    return CampaignDetailResponse(
        id=campaign.id,
        name=campaign.name,
        description=campaign.description,
        status=campaign.status,
        start_date=campaign.start_date,
        end_date=campaign.end_date,
        created_at=campaign.created_at,
        updated_at=campaign.updated_at,
        advertisements=advertisements,
        devices=devices,
        deployment_stats=deployment_stats
    )

@app.post("/campaigns/{campaign_id}/deploy")
async def deploy_campaign(
    campaign_id: int,
    deployment_request: CampaignDeploymentRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Deploy a marketing campaign to selected devices"""
    campaign = await get_campaign_by_id(db, campaign_id, current_user.id)
    if not campaign:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Campaign not found"
        )

    # Get selected devices
    selected_devices = await get_devices_by_selection_criteria(
        db, deployment_request.device_selection, current_user.id
    )

    if not selected_devices:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No devices selected for deployment"
        )

    # Deploy campaign to devices
    await deploy_campaign_to_devices(db, campaign_id, selected_devices, deployment_request.advertisements)

    # Update campaign status
    campaign.status = "active"
    campaign.updated_at = datetime.now(timezone.utc)
    await db.commit()

    # Send MQTT commands to devices (this will be implemented in the deployment engine)
    deployment_results = await send_campaign_commands_to_devices(
        campaign_id, selected_devices, deployment_request.advertisements, db
    )

    return {
        "message": f"Campaign deployed to {len(selected_devices)} devices",
        "campaign_id": campaign_id,
        "devices_count": len(selected_devices),
        "deployment_results": deployment_results,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

# Device Tag Endpoints
@app.post("/devices/{device_id}/tags", response_model=DeviceTagResponse)
async def add_tag_to_device(
    device_id: int,
    tag_data: DeviceTagCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Add a tag to a device"""
    device_tag = await add_device_tag(db, device_id, tag_data, current_user.id)
    return DeviceTagResponse(
        id=device_tag.id,
        device_id=device_tag.device_id,
        tag_name=device_tag.tag_name,
        tag_value=device_tag.tag_value,
        created_at=device_tag.created_at
    )

@app.get("/devices/{device_id}/tags", response_model=List[DeviceTagResponse])
async def get_device_tags_endpoint(
    device_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all tags for a device"""
    tags = await get_device_tags(db, device_id, current_user.id)
    return [
        DeviceTagResponse(
            id=tag.id,
            device_id=tag.device_id,
            tag_name=tag.tag_name,
            tag_value=tag.tag_value,
            created_at=tag.created_at
        )
        for tag in tags
    ]

@app.delete("/devices/{device_id}/tags/{tag_id}")
async def delete_device_tag(
    device_id: int,
    tag_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a device tag"""
    from sqlalchemy import select

    # Verify device ownership
    device = await get_device_by_id(db, device_id, current_user.id)
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )

    # Get and delete tag
    result = await db.execute(
        select(DeviceTag).where(
            DeviceTag.id == tag_id,
            DeviceTag.device_id == device_id
        )
    )
    tag = result.scalar_one_or_none()

    if not tag:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tag not found"
        )

    await db.delete(tag)
    await db.commit()
    return {"message": "Tag deleted successfully"}

# Device Response Endpoints
@app.get("/devices/{device_id}/responses")
async def get_device_responses(
    device_id: int,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get recent responses from a device"""
    from sqlalchemy import select

    # Verify device ownership
    device = await get_device_by_id(db, device_id, current_user.id)
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )

    # Get device responses
    result = await db.execute(
        select(DeviceResponse).where(
            DeviceResponse.device_id == device_id
        ).order_by(DeviceResponse.timestamp.desc()).limit(limit)
    )
    responses = result.scalars().all()

    return [
        {
            "id": response.id,
            "command_type": response.command_type,
            "response_data": json.loads(response.response_data),
            "campaign_id": response.campaign_id,
            "timestamp": response.timestamp
        }
        for response in responses
    ]

@app.get("/campaigns/{campaign_id}/responses")
async def get_campaign_responses(
    campaign_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all device responses for a campaign"""
    from sqlalchemy import select

    # Verify campaign ownership
    campaign = await get_campaign_by_id(db, campaign_id, current_user.id)
    if not campaign:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Campaign not found"
        )

    # Get campaign responses
    result = await db.execute(
        select(DeviceResponse).join(Device).where(
            DeviceResponse.campaign_id == campaign_id
        ).order_by(DeviceResponse.timestamp.desc())
    )
    responses = result.all()

    return [
        {
            "id": response.id,
            "device_id": response.device_id,
            "command_type": response.command_type,
            "response_data": json.loads(response.response_data),
            "timestamp": response.timestamp
        }
        for response in responses
    ]

@app.delete("/campaigns/{campaign_id}")
async def delete_campaign(
    campaign_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a marketing campaign and all its related data"""
    from sqlalchemy import select, delete

    # Verify campaign ownership
    campaign = await get_campaign_by_id(db, campaign_id, current_user.id)
    if not campaign:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Campaign not found"
        )

    try:
        # Delete related data in correct order to avoid foreign key violations
        # Using text() for raw SQL to avoid SQLAlchemy model issues
        from sqlalchemy import text

        # 1. Delete device responses
        await db.execute(
            text("DELETE FROM device_responses WHERE campaign_id = :campaign_id"),
            {"campaign_id": campaign_id}
        )

        # 2. Delete campaign devices
        await db.execute(
            text("DELETE FROM campaign_devices WHERE campaign_id = :campaign_id"),
            {"campaign_id": campaign_id}
        )

        # 3. Delete campaign advertisements
        await db.execute(
            text("DELETE FROM campaign_advertisements WHERE campaign_id = :campaign_id"),
            {"campaign_id": campaign_id}
        )

        # 4. Finally delete the campaign itself
        await db.delete(campaign)
        await db.commit()

        return {"message": "Campaign deleted successfully"}

    except Exception as e:
        await db.rollback()
        import logging
        logging.error(f"Error deleting campaign {campaign_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to delete campaign: {str(e)}"
        )

@app.post("/mqtt/broadcast/{topic_suffix}")
async def broadcast_message_to_topic(
    topic_suffix: str,
    message: dict,
    current_user: User = Depends(get_current_user)
):
    """Broadcast a custom message to a specific MQTT topic"""

    if not mqtt_service.connected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="MQTT service not connected"
        )

    # Construct full topic
    full_topic = f"catiline/{topic_suffix}"

    try:
        message_with_metadata = {
            **message,
            "sender": current_user.email,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

        result = mqtt_service.client.publish(full_topic, json.dumps(message_with_metadata), qos=1)

        if result.rc == mqtt.MQTT_ERR_SUCCESS:
            return {
                "success": True,
                "message": "Message broadcasted successfully",
                "topic": full_topic,
                "payload": message_with_metadata
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to broadcast message, error code: {result.rc}"
            )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to broadcast message: {str(e)}"
        )
