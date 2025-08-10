import os
from datetime import datetime, timedelta, timezone
from typing import Optional
import json
import secrets
import urllib.parse

from fastapi import FastAPI, HTTPException, Depends, status, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import RedirectResponse
from sqlalchemy import Column, Integer, String, ForeignKey, Text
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

# Database setup - Aiven PostgreSQL
POSTGRES_URI = os.getenv("POSTGRES_URI")
DEBUG = os.getenv("DEBUG", "false").lower() == "true"

if not POSTGRES_URI:
    raise ValueError("POSTGRES_URI environment variable is required")

DATABASE_URL = POSTGRES_URI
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
    priority = Column(String, default="medium")
    tags = Column(Text)  # JSON string of tags
    google_drive_file_id = Column(String, nullable=False)
    public_share_link = Column(String, nullable=False)
    file_size = Column(Integer)  # in bytes
    duration = Column(String)  # video duration
    resolution = Column(String, default="8K")
    scheduled_start = Column(TIMESTAMP(timezone=True))
    scheduled_end = Column(TIMESTAMP(timezone=True))
    status = Column(String, default="active")  # active, scheduled, paused
    created_at = Column(TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationship to user
    user = relationship("User")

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

class DeviceResponse(BaseModel):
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
    priority: str = "medium"
    tags: Optional[str] = None
    scheduled_start: Optional[datetime] = None
    scheduled_end: Optional[datetime] = None

class AdvertisementResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    category: Optional[str]
    priority: str
    tags: Optional[str]
    google_drive_file_id: str
    public_share_link: str
    file_size: Optional[int]
    duration: Optional[str]
    resolution: str
    scheduled_start: Optional[datetime]
    scheduled_end: Optional[datetime]
    status: str
    created_at: datetime
    updated_at: datetime

class UploadResponse(BaseModel):
    message: str
    advertisement: AdvertisementResponse
    public_link: str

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

async def get_db():
    async with async_session() as session:
        try:
            yield session
        finally:
            await session.close()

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
    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Create a test user if it doesn't exist
    async with async_session() as db:
        existing_user = await get_user_by_email(db, "admin@iotdevices.com")
        if not existing_user:
            await create_user(db, "admin@iotdevices.com", "iotadmin123")
            print("Created test user: admin@iotdevices.com / iotadmin123")

@app.get("/")
async def read_root():
    return {"message": "IoT Device Manager API is running"}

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
@app.post("/devices", response_model=DeviceResponse)
async def add_device(
    device_data: DeviceCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Add a new device for the authenticated user"""
    device = await create_device(db, device_data, current_user.id)
    return DeviceResponse(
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

@app.get("/devices", response_model=list[DeviceResponse])
async def get_devices(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all devices for the authenticated user"""
    devices = await get_user_devices(db, current_user.id)
    return [
        DeviceResponse(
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

@app.get("/devices/{device_id}", response_model=DeviceResponse)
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

    return DeviceResponse(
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

@app.put("/devices/{device_id}", response_model=DeviceResponse)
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
        return DeviceResponse(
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
    priority: str = Form("medium"),
    tags: str = Form(None),
    scheduled_start: str = Form(None),
    scheduled_end: str = Form(None),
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

        # Parse datetime strings if provided
        scheduled_start_dt = None
        scheduled_end_dt = None
        if scheduled_start:
            try:
                scheduled_start_dt = datetime.fromisoformat(scheduled_start.replace('Z', '+00:00'))
            except ValueError:
                pass
        if scheduled_end:
            try:
                scheduled_end_dt = datetime.fromisoformat(scheduled_end.replace('Z', '+00:00'))
            except ValueError:
                pass

        # Create advertisement record
        advertisement = Advertisement(
            user_id=current_user.id,
            title=title,
            description=description,
            category=category,
            priority=priority,
            tags=tags,
            google_drive_file_id=drive_result['file_id'],
            public_share_link=drive_result['public_link'],
            file_size=len(file_content),
            scheduled_start=scheduled_start_dt,
            scheduled_end=scheduled_end_dt,
            status="active" if not scheduled_start_dt else "scheduled"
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
                priority=advertisement.priority,
                tags=advertisement.tags,
                google_drive_file_id=advertisement.google_drive_file_id,
                public_share_link=advertisement.public_share_link,
                file_size=advertisement.file_size,
                duration=advertisement.duration,
                resolution=advertisement.resolution,
                scheduled_start=advertisement.scheduled_start,
                scheduled_end=advertisement.scheduled_end,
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
            priority=ad.priority,
            tags=ad.tags,
            google_drive_file_id=ad.google_drive_file_id,
            public_share_link=ad.public_share_link,
            file_size=ad.file_size,
            duration=ad.duration,
            resolution=ad.resolution,
            scheduled_start=ad.scheduled_start,
            scheduled_end=ad.scheduled_end,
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
        # Optionally delete from Google Drive as well
        # This would require additional API call to Google Drive

        await db.delete(advertisement)
        await db.commit()
        return {"message": "Advertisement deleted successfully"}
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to delete advertisement"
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
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
