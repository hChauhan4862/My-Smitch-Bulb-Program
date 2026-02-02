# Device scanner module for discovering Smitch bulbs on network

import socket
import threading
import ipaddress
import time
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Optional
import logging

from smitch_builder import DeviceSettingName, prepareCommand
from models import DeviceInfo
from config import SCAN_TIMEOUT, SCAN_THREADS, DEFAULT_PORT, DEFAULT_NETWORK

logger = logging.getLogger(__name__)

class SmitchDeviceScanner:
    """Fast network scanner to find Smitch smart bulbs"""
    
    def __init__(self):
        self.max_threads = SCAN_THREADS
        self.found_devices = []
        self.scan_lock = threading.Lock()
        self.scanned_count = 0
        self.total_ips = 0
    
    def get_target_network(self, network_range: str = None) -> ipaddress.IPv4Network:
        """Get target network range"""
        if network_range:
            return ipaddress.IPv4Network(network_range)
        return ipaddress.IPv4Network(DEFAULT_NETWORK)
    
    def check_port_open(self, ip: str, port: int = DEFAULT_PORT) -> bool:
        """Quick check if port is open"""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.settimeout(1)  # Quick port check
                result = sock.connect_ex((ip, port))
                return result == 0
        except:
            return False
    
    def validate_smitch_bulb(self, ip: str, timeout: int = SCAN_TIMEOUT) -> tuple[bool, Optional[str], float]:
        """Validate if device is a Smitch bulb and get device info"""
        start_time = time.time()
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.settimeout(timeout)
                sock.connect((ip, DEFAULT_PORT))
                
                # Send status command
                status_cmd = prepareCommand(DeviceSettingName.STATUS)
                command_bytes = (status_cmd + "\r").encode('utf-8')
                sock.send(command_bytes)
                
                # Get response
                response = sock.recv(1024).decode('utf-8', errors='ignore').strip()
                response_time = (time.time() - start_time) * 1000
                
                # Basic validation - check if it responds meaningfully
                if response and len(response) > 10:
                    return True, response, response_time
                else:
                    return False, "Invalid response", response_time
                    
        except Exception as e:
            response_time = (time.time() - start_time) * 1000
            return False, str(e), response_time
    
    def scan_single_ip(self, ip_str: str, timeout: int = SCAN_TIMEOUT) -> Optional[DeviceInfo]:
        """Scan a single IP address"""
        try:
            # Update progress
            with self.scan_lock:
                self.scanned_count += 1
                if self.scanned_count % 25 == 0:
                    progress = (self.scanned_count / self.total_ips) * 100
                    logger.info(f"Scan progress: {self.scanned_count}/{self.total_ips} ({progress:.1f}%)")
            
            # Quick port check first
            if not self.check_port_open(ip_str):
                return None
            
            logger.info(f"Port 80 open on {ip_str} - validating...")
            
            # Validate if it's a Smitch bulb
            is_bulb, response, response_time = self.validate_smitch_bulb(ip_str, timeout)
            
            if is_bulb:
                device_info = DeviceInfo(
                    ip=ip_str,
                    response_time_ms=response_time
                )
                
                # Try to parse response for device details
                try:
                    if response.startswith('{'):
                        data = json.loads(response)
                        device_info.mac_address = data.get('mac_address')
                        device_info.device_id = data.get('device_id')
                        device_info.firmware_version = data.get('firmware_version')
                        device_info.status = data.get('values', [{}])[0] if data.get('values') else None
                except:
                    # Response parsing failed, but still a valid bulb
                    pass
                
                logger.info(f"✅ Smitch bulb found at {ip_str}")
                return device_info
            else:
                logger.debug(f"❌ {ip_str} is not a Smitch bulb: {response}")
                return None
                
        except Exception as e:
            logger.debug(f"Error scanning {ip_str}: {e}")
            return None
    
    def scan_network(self, network_range: str = None, timeout: int = SCAN_TIMEOUT) -> List[DeviceInfo]:
        """Scan network range for Smitch bulbs"""
        logger.info(f"🔍 Starting network scan (timeout: {timeout}s)")
        
        target_network = self.get_target_network(network_range)
        ip_list = [str(ip) for ip in target_network.hosts()]
        
        self.total_ips = len(ip_list)
        self.scanned_count = 0
        self.found_devices = []
        
        logger.info(f"🚀 Scanning {self.total_ips} IP addresses for Smitch bulbs...")
        logger.info(f"⚡ Using {self.max_threads} threads with {timeout}s timeout")
        
        start_time = time.time()
        
        with ThreadPoolExecutor(max_workers=self.max_threads) as executor:
            future_to_ip = {executor.submit(self.scan_single_ip, ip, timeout): ip for ip in ip_list}
            
            for future in as_completed(future_to_ip, timeout=timeout + 5):
                try:
                    result = future.result()
                    if result:
                        self.found_devices.append(result)
                except Exception as e:
                    logger.debug(f"Future exception: {e}")
        
        scan_time = time.time() - start_time
        
        logger.info(f"✅ Scan completed in {scan_time:.2f} seconds")
        logger.info(f"📡 Found {len(self.found_devices)} Smitch bulb(s)")
        
        for i, device in enumerate(self.found_devices, 1):
            logger.info(f"  {i}. 💡 Bulb at {device.ip} (Response: {device.response_time_ms:.0f}ms)")
        
        return self.found_devices