import os
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.dialects.postgresql import TIMESTAMP
from sqlalchemy.orm import relationship
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.exc import IntegrityError
from passlib.context import CryptContext
from jose import JWTError, jwt
from pydantic import BaseModel, EmailStr
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Configuration from environment variables
SECRET_KEY = os.getenv("SECRET_KEY", "fallback-secret-key-for-development")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))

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
