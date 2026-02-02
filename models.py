# Pydantic models for API requests and responses

from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum

class DeviceSettingName(str, Enum):
    RGB = "RGB"
    STATUS = "STATUS"
    FLASH = "FLASH"
    RAINBOW = "RAINBOW"
    CANDLE = "CANDLE"
    BRIGHTNESS = "BRIGHTNESS"
    POWER = "POWER"
    TEMPERATURE = "TEMPERATURE"

class CommandRequest(BaseModel):
    """Request model for sending commands to bulb"""
    ip: str = Field(..., description="Target bulb IP address")
    setting: DeviceSettingName = Field(..., description="Command type")
    
    # Optional parameters for different command types
    OnOff: Optional[bool] = Field(True, description="On/Off state for power, effects")
    red: Optional[int] = Field(0, ge=0, le=255, description="Red color value")
    green: Optional[int] = Field(0, ge=0, le=255, description="Green color value")
    blue: Optional[int] = Field(0, ge=0, le=255, description="Blue color value")
    brightness: Optional[int] = Field(50, ge=5, le=100, description="Brightness percentage")
    temperature: Optional[int] = Field(4000, ge=2700, le=6500, description="Color temperature in Kelvin")

class CommandResponse(BaseModel):
    """Response model for command execution"""
    success: bool
    ip: str
    command_sent: str
    response: Optional[str] = None
    response_time_ms: float
    error: Optional[str] = None

class DeviceInfo(BaseModel):
    """Model for discovered bulb information"""
    ip: str
    mac_address: Optional[str] = None
    device_id: Optional[str] = None
    firmware_version: Optional[str] = None
    status: Optional[dict] = None
    response_time_ms: float

class ScanResponse(BaseModel):
    """Response model for device scan"""
    found_devices: List[DeviceInfo]
    scan_time_seconds: float
    total_ips_scanned: int
    network_range: str