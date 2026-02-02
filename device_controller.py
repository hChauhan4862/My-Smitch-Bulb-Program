# Device controller module for sending commands to Smitch bulbs

import socket
import time
import logging
from typing import Optional, Tuple

from smitch_builder import DeviceSettingName, prepareCommand
from models import CommandRequest, CommandResponse
from config import COMMAND_TIMEOUT, DEFAULT_PORT

logger = logging.getLogger(__name__)

class SmitchDeviceController:
    """Controller for sending commands to Smitch bulbs"""
    
    def __init__(self):
        self.timeout = COMMAND_TIMEOUT
    
    def send_command(self, request: CommandRequest) -> CommandResponse:
        """Send command to bulb and get response"""
        logger.info(f"📤 Sending command to {request.ip}: {request.setting}")
        
        start_time = time.time()
        
        try:
            # Build command using smitch_builder
            command = self._build_command(request)
            logger.debug(f"Built command: {command}")
            
            # Send command
            response_data = self._send_tcp_command(request.ip, command)
            
            response_time = (time.time() - start_time) * 1000
            
            return CommandResponse(
                success=True,
                ip=request.ip,
                command_sent=command,
                response=response_data,
                response_time_ms=response_time
            )
            
        except Exception as e:
            response_time = (time.time() - start_time) * 1000
            logger.error(f"❌ Command failed for {request.ip}: {e}")
            
            return CommandResponse(
                success=False,
                ip=request.ip,
                command_sent="",
                response_time_ms=response_time,
                error=str(e)
            )
    
    def _build_command(self, request: CommandRequest) -> str:
        """Build command string using smitch_builder"""
        # Map API enum to smitch_builder enum
        setting_map = {
            "RGB": DeviceSettingName.RGB,
            "STATUS": DeviceSettingName.STATUS,
            "FLASH": DeviceSettingName.FLASH,
            "RAINBOW": DeviceSettingName.RAINBOW,
            "CANDLE": DeviceSettingName.CANDLE,
            "BRIGHTNESS": DeviceSettingName.BRIGHTNESS,
            "POWER": DeviceSettingName.POWER,
            "TEMPERATURE": DeviceSettingName.TEMPERATURE
        }
        
        setting = setting_map[request.setting]
        
        # Build command with all parameters
        return prepareCommand(
            setting_name=setting,
            OnOff=request.OnOff,
            red=request.red,
            green=request.green,
            blue=request.blue,
            brightness=request.brightness,
            temperature=request.temperature
        )
    
    def _send_tcp_command(self, ip: str, command: str) -> Optional[str]:
        """Send TCP command to bulb"""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.settimeout(self.timeout)
                sock.connect((ip, DEFAULT_PORT))
                
                # Send command with carriage return
                command_bytes = (command + "\r").encode('utf-8')
                sock.send(command_bytes)
                
                # Receive response
                response = sock.recv(1024).decode('utf-8', errors='ignore')
                return response.strip()
                
        except socket.timeout:
            raise Exception(f"Timeout: No response from {ip}:{DEFAULT_PORT} within {self.timeout}s")
        except ConnectionRefusedError:
            raise Exception(f"Connection refused: {ip}:{DEFAULT_PORT} not reachable")
        except Exception as e:
            raise Exception(f"Network error: {e}")