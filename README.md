# ESP Device Pool

A Python client library for managing ESP devices through a centralized ESP Device Server. This package provides a simple interface for acquiring, flashing, monitoring, and managing ESP32/ESP8266 devices in a shared pool.

## Features

- **Device Management**: Acquire and release ESP devices from a shared pool
- **Firmware Flashing**: Flash applications to devices from ESP-IDF build directories
- **Device Monitoring**: Monitor device output with configurable timeouts
- **Device Control**: Reset, erase flash, and run esptool commands
- **Context Manager Support**: Safe device acquisition with automatic cleanup
- **CLI Interface**: Command-line tools for device operations

## Installation

### From Source
```bash
git clone <repository-url>
cd esp_device_pool
pip install -e .
```

### Dependencies
- Python 3.6+
- requests>=2.25.0
- ESP-IDF (for building examples)

## Quick Start

### Using the Python Library

```python
from esp_device_pool import ESPDevicePool

# Initialize client
client = ESPDevicePool("http://your-server:5000")

# Acquire a device
if client.acquire_device("ESP32"):
    try:
        # Flash firmware
        result = client.flash_app("/path/to/build")
        if result['success']:
            print("Flash successful!")
        
        # Reset device
        client.reset()
        
        # Monitor output
        monitor_result = client.monitor(timeout=30)
        print(monitor_result['output'])
        
    finally:
        # Release device
        client.release_device()
```

### Using Context Manager (Recommended)

```python
from esp_device_pool import ESPDevicePool

client = ESPDevicePool("http://your-server:5000")

with client.acquired_device("ESP32") as device:
    if device.is_acquired:
        device.flash_app("/path/to/build")
        device.reset()
        device.monitor(timeout=30)
    # Device automatically released when exiting context
```

### Using the CLI

```bash
# List available devices
python -m esp_device_pool list

# Acquire a device
python -m esp_device_pool acquire ESP32

# Flash firmware
python -m esp_device_pool flash /path/to/build

# Monitor device
python -m esp_device_pool monitor --timeout 30

# Release device
python -m esp_device_pool release
```

## Configuration

Set the `ESP_SERVER_URL` environment variable to point to your ESP Device Server:

```bash
export ESP_SERVER_URL="<ESP_SERVER_URL>"
```

## API Reference

### ESPDevicePool

Main client class for device operations.

#### Methods

- `acquire_device(chip_type, device_id=None, timeout=None)` - Acquire a device
- `release_device()` - Release the currently held device
- `flash_app(build_dir)` - Flash firmware from build directory
- `reset()` - Reset the device
- `monitor(timeout=None, expected_text=None)` - Monitor device output
- `erase_flash()` - Erase the entire flash
- `get_devices()` - Get list of all available devices

### DeviceInfo

Data class containing device information.

- `chip_type` - Type of ESP chip (ESP32, ESP32C3, etc.)
- `device_id` - Unique device identifier
- `port` - Serial port for device communication
- `is_acquired` - Whether the device is currently acquired

## Examples

### Complete Workflow Example

```python
from esp_device_pool import ESPDevicePool

def test_esp_device():
    client = ESPDevicePool("<ESP_SERVER_URL>")
    
    # Acquire device
    if not client.acquire_device("ESP32", timeout=300):
        print("Failed to acquire device")
        return
    
    try:
        # Flash hello_world example
        result = client.flash_app("/path/to/hello_world/build")
        if not result['success']:
            print(f"Flash failed: {result['error']}")
            return
        
        # Reset and monitor
        client.reset()
        monitor_result = client.monitor(timeout=30)
        print("Device output:", monitor_result['output'])
        
    finally:
        client.release_device()

if __name__ == "__main__":
    test_esp_device()
```

## Testing

Run the local test script:

```bash
cd tests
./test.sh
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

MIT License - see LICENSE file for details.

## Support

For issues and questions, please open an issue on the repository. 