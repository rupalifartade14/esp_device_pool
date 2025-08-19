"""ESP Device Pool - Python client for ESP Device Server.

Example:
    >>> from esp_device_pool import ESPDevicePool
    >>> 
    >>> # Manual device management
    >>> client = ESPDevicePool("http://server:5000")
    >>> if client.acquire_device("ESP32"):
    >>>     client.flash_app("path/to/build")
    >>>     client.reset()
    >>>     client.release_device()
    >>>
    >>> # Release all devices (use with caution)
    >>> client.release_all()  # Simple version
    >>> client.release_all(force=True)  # Force release with warnings
"""

# Version information
from .__version__ import __version__, __author__, __email__, __description__, __url__, __license__

import os
import tarfile
import tempfile
import requests
from typing import Dict, List, Tuple, Optional, Union
from dataclasses import dataclass

@dataclass
class DeviceInfo:
    """Information about an acquired device."""
    chip_type: str
    device_id: str
    port: str
    is_acquired: bool = True

    def __str__(self) -> str:
        return f"{self.chip_type} (ID: {self.device_id}, Port: {self.port})"

class ESPDevicePool:
    """Client for interacting with ESP Device Server."""
    
    def __init__(
        self,
        server_url: str = None,
        default_chip_type: str = "ESP32",
        default_timeout: int = 30
    ):
        """Initialize the client.
        
        Args:
            server_url: URL of the ESP Device Server. If not provided, will try to read from ESP_SERVER_URL env var.
            default_chip_type: Default chip type to use when acquiring devices (default: "ESP32")
            default_timeout: Default timeout for operations in seconds (default: 30)
        """
        self.server_url = server_url or os.getenv('ESP_SERVER_URL')
        if not self.server_url:
            raise ValueError("Server URL must be provided either as argument or ESP_SERVER_URL environment variable")
            
        # Remove trailing slash if present
        self.server_url = self.server_url.rstrip('/')
        
        # Configuration
        self.default_chip_type = default_chip_type
        self.default_timeout = default_timeout
        
        # Current device state
        self.device: Optional[DeviceInfo] = None

    def acquire_device(
        self,
        chip_type: str = None,
        device_id: str = None,
        timeout: int = None
    ) -> bool:
        """Acquire a device for use.
        
        Args:
            chip_type: Type of chip to request (e.g. "ESP32", "ESP8266"). Case insensitive.
            device_id: Optional specific device ID
            timeout: How long to wait for device (seconds)
            
        Returns:
            True if device acquired successfully
        """
        # Use defaults and normalize chip type
        chip_type = (chip_type or self.default_chip_type).upper()
        timeout = timeout if timeout is not None else self.default_timeout

        try:
            # Get available devices first to check valid chip types
            response = requests.get(f"{self.server_url}/devices")
            response.raise_for_status()
            available_types = {ct.upper(): ct for ct in response.json().keys()}
            
            # Convert to actual chip type name if found
            if chip_type in available_types:
                chip_type = available_types[chip_type]
            else:
                return False

            # Request device
            response = requests.post(
                f"{self.server_url}/device/request",
                json={
                    "type": chip_type,
                    "device_id": device_id,
                    "timeout": timeout
                }
            )
            response.raise_for_status()
            result = response.json()
            
            if "error" in result:
                return False
                
            self.device = DeviceInfo(
                chip_type=result["chip_type"],
                device_id=result["device_id"],
                port=result["port"]
            )
            return True
            
        except requests.exceptions.RequestException:
            self.device = None
            return False

    def release_device(self) -> bool:
        """Release currently held device."""
        if not self.device:
            return True
            
        try:
            response = requests.post(
                f"{self.server_url}/device/release/{self.device.chip_type}/{self.device.device_id}"
            )
            response.raise_for_status()
            self.device = None
            return True
        except requests.exceptions.RequestException:
            return False

    def release_all(self, force: bool = False) -> Dict:
        """Release all devices on the server.
        
        Args:
            force: If True, show warnings about potential disruption
            
        Returns:
            Dict with operation result including count of released devices
        """
        try:
            response = requests.post(f"{self.server_url}/devices/release_all")
            response.raise_for_status()
            result = response.json()
            
            if self.device:
                self.device = None
                
            if force:
                return {
                    "success": True,
                    "warning": "⚠️ Released all devices. Other operations may have been disrupted.",
                    "released_count": result["released_count"]
                }
            return {
                "success": True,
                "released_count": result["released_count"]
            }
        except requests.exceptions.RequestException as e:
            return {"success": False, "error": str(e)}

    def get_devices(self) -> Dict:
        """Get list of all devices and their status.
        
        Returns:
            Dict with device information by chip type and device ID
        """
        try:
            response = requests.get(f"{self.server_url}/devices")
            response.raise_for_status()
            return {
                "success": True,
                "devices": response.json()
            }
        except requests.exceptions.RequestException as e:
            return {"success": False, "error": str(e)}

    @property 
    def is_acquired(self) -> bool:
        """Check if a device is currently acquired."""
        return self.device is not None and self.device.is_acquired

    def _check_device(self) -> Optional[Dict]:
        """Check if device is acquired and return error dict if not."""
        if not self.is_acquired:
            return {"success": False, "error": "No device acquired"}
        return None

    def flash_app(self, build_dir: str) -> Dict:
        """Flash an application to the device from a build directory."""
        if error := self._check_device():
            return error
            
        build_dir = os.path.abspath(build_dir)
        if not os.path.exists(build_dir):
            return {"success": False, "error": f"Build directory not found: {build_dir}"}

        try:
            # Create tarfile with only the essential files
            with tempfile.NamedTemporaryFile(suffix='.tar.gz', delete=False) as tmp:
                with tarfile.open(tmp.name, 'w:gz') as tar:
                    current_dir = os.getcwd()
                    os.chdir(build_dir)
                    try:
                        # First read flash_args to know what files we need
                        if not os.path.exists('flash_args'):
                            return {"success": False, "error": "flash_args not found in build directory"}
                            
                        with open('flash_args', 'r') as f:
                            flash_args_content = f.read().strip()
                            
                        # Parse flash_args for required files
                        required_files = ['flash_args']  # Always need flash_args
                        for line in flash_args_content.splitlines():
                            line = line.strip()
                            if not line:
                                continue
                            parts = line.split()
                            if len(parts) == 2 and not parts[0].startswith('--'):
                                _, bin_file = parts
                                if bin_file:
                                    required_files.append(bin_file)
                                    # Also ensure the directory exists
                                    dir_path = os.path.dirname(bin_file)
                                    if dir_path:
                                        os.makedirs(dir_path, exist_ok=True)

                        # Verify and add required files
                        for file in required_files:
                            if not file:
                                continue
                            if os.path.exists(file):
                                tar.add(file)
                            else:
                                return {"success": False, "error": f"Required file not found: {file}"}
                    finally:
                        os.chdir(current_dir)
                
                # Send to server
                with open(tmp.name, 'rb') as f:
                    response = requests.post(
                        f"{self.server_url}/device/flash_from_build/"
                        f"{self.device.chip_type}/{self.device.device_id}",
                        data=f.read()
                    )
                    
            response.raise_for_status()
            result = response.json()
            
            # Debug: Print what the server returned
            print(f"Server response: {result}")
            
            # Check if the server response indicates success
            if result.get("success") is False:
                return {"success": False, "error": result.get("error", "Server reported failure")}
            
            result["device"] = str(self.device)
            return result
            
        except Exception as e:
            return {"success": False, "error": str(e)}

    def reset(self) -> Dict:
        """Reset/run the current device."""
        if error := self._check_device():
            return error
        return self._run_esptool_command("run")

    def erase_flash(self) -> Dict:
        """Erase the entire flash."""
        if error := self._check_device():
            return error
        return self._run_esptool_command("erase_flash")

    def _run_esptool_command(self, command: str, args: List[str] = None, binary_data: Dict[str, bytes] = None) -> Dict:
        """Run an esptool command on the current device.
        
        Args:
            command: The esptool command to run
            args: Optional list of arguments
            binary_data: Optional dict of filename to binary data for flash operations
        """
        if error := self._check_device():
            return error
            
        try:
            response = requests.post(
                f"{self.server_url}/device/esptool/"
                f"{self.device.chip_type}/{self.device.device_id}",
                json={
                    "command": command,
                    "args": args,
                    "binary_data": binary_data
                }
            )
            response.raise_for_status()
            result = response.json()
            
            # Add device info to result
            result["device"] = str(self.device)
            return result
        except requests.exceptions.RequestException as e:
            return {"success": False, "error": str(e)}

    def monitor(self, timeout: int = None, expected_text: str = None) -> Dict:
        """Monitor device output.
        
        Args:
            timeout: How long to monitor (seconds)
            expected_text: Optional text to wait for
            
        Returns:
            Dict with monitor output and status
        """
        if error := self._check_device():
            return error
            
        timeout = timeout if timeout is not None else self.default_timeout
            
        try:
            response = requests.post(
                f"{self.server_url}/device/monitor/"
                f"{self.device.chip_type}/{self.device.device_id}",
                json={
                    "timeout": timeout,
                    "expected_text": expected_text
                }
            )
            response.raise_for_status()
            result = response.json()
            
            # Debug: Print what the server returned
            print(f"Monitor server response: {result}")
            
            # Check if the server response indicates success
            if result.get("success") is False:
                return {"success": False, "error": result.get("error", "Server reported failure")}
            
            # Add device info to result
            result["device"] = str(self.device)
            return result
        except requests.exceptions.RequestException as e:
            return {"success": False, "error": str(e)}

# Explicitly export the main classes
__all__ = ['ESPDevicePool', 'DeviceInfo'] 