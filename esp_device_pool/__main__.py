#!/usr/bin/env python3
"""Command-line interface for ESP Device Pool.

Usage:
    python -m esp_device_pool <command> [options]

Commands:
    list                        List all devices
    acquire <chip_type>        Acquire a device (saves device info to .device)
    flash <build_dir>         Flash firmware to acquired device
    reset                      Reset acquired device
    monitor [--text=<text>]    Monitor device output
    release                    Release acquired device
    release-all               Release all devices (use --force for forced release)
"""

import os
import sys
import json
import argparse
from esp_device_pool import ESPDevicePool, DeviceInfo 

def save_device_info(client):
    """Save device info to .device file."""
    if not client or not client.device:
        return
    with open('.device', 'w') as f:
        json.dump({
            'chip_type': client.device.chip_type,
            'device_id': client.device.device_id,
            'port': client.device.port
        }, f)

def load_device_info():
    """Load device info from .device file."""
    try:
        with open('.device', 'r') as f:
            return json.load(f)
    except:
        return None

def list_devices(args):
    """List all devices."""
    client = ESPDevicePool(args.server_url)
    result = client.get_devices()
    if result['success']:
        print("\nAvailable Devices:")
        print("=================")
        for chip_type, devices in result['devices'].items():
            print(f"\n{chip_type}:")
            for device_id, info in devices.items():
                status = "🔒 LOCKED" if info['locked'] else "✓ FREE"
                print(f"  {device_id}: {info['port']} [{status}]")
    else:
        print(f"Error: {result.get('error', 'Unknown error')}")
        sys.exit(1)

def acquire_device(args):
    """Acquire a device."""
    client = ESPDevicePool(args.server_url)
    if client.acquire_device(args.chip_type, device_id=args.device_id, timeout=args.timeout):
        print(f"Successfully acquired: {client.device}")
        save_device_info(client)
    else:
        print("Failed to acquire device")
        sys.exit(1)

def flash_app(args):
    """Flash firmware to device."""
    client = ESPDevicePool(args.server_url)
    device_info = load_device_info()
    if not device_info:
        print("No device info found. Run 'acquire' first.")
        sys.exit(1)

    # Set device info directly
    client.device = DeviceInfo(
        chip_type=device_info['chip_type'],
        device_id=device_info['device_id'],
        port=device_info['port']
    )
    
    result = client.flash_app(args.build_dir)
    if not result['success']:
        print(f"Flash failed: {result.get('error', 'Unknown error')}")
        sys.exit(1)
    print("Flash successful!")

def reset_device(args):
    """Reset the device."""
    client = ESPDevicePool(args.server_url)
    device_info = load_device_info()
    if not device_info:
        print("No device info found. Run 'acquire' first.")
        sys.exit(1)

    # Set device info directly
    client.device = DeviceInfo(
        chip_type=device_info['chip_type'],
        device_id=device_info['device_id'],
        port=device_info['port']
    )
    
    result = client.reset()
    if not result['success']:
        print(f"Reset failed: {result.get('error', 'Unknown error')}")
        sys.exit(1)
    print("Reset successful!")

def monitor_device(args):
    """Monitor device output."""
    client = ESPDevicePool(args.server_url)
    device_info = load_device_info()
    if not device_info:
        print("No device info found. Run 'acquire' first.")
        sys.exit(1)

    # Set device info directly
    client.device = DeviceInfo(
        chip_type=device_info['chip_type'],
        device_id=device_info['device_id'],
        port=device_info['port']
    )
    
    result = client.monitor(timeout=args.timeout, expected_text=args.text)
    if not result['success']:
        print(f"Monitor failed: {result.get('error', 'Unknown error')}")
        sys.exit(1)
        
    print(result.get('output', ''))
    
    if args.text and not result.get('found_text'):
        print(f"\nWarning: Expected text '{args.text}' not found!")
        sys.exit(1)

def release_device(args):
    """Release the device."""
    client = ESPDevicePool(args.server_url)
    device_info = load_device_info()
    if not device_info:
        print("No device info found.")
        return

    # Set device info and release
    device = DeviceInfo(
        chip_type=device_info['chip_type'],
        device_id=device_info['device_id'],
        port=device_info['port']
    )
    
    # Store device info for message before releasing
    device_str = str(device)
    
    # Set device and release
    client.device = device
    if client.release_device():
        print(f"Released device: {device_str}")
        if os.path.exists('.device'):
            os.remove('.device')
    else:
        print("Failed to release device")

def release_all(args):
    """Release all devices."""
    client = ESPDevicePool(args.server_url)
    result = client.release_all(force=args.force)
    if result['success']:
        print(f"Released {result['released_count']} devices")
        if os.path.exists('.device'):
            os.remove('.device')
    else:
        print(f"Error: {result.get('error', 'Unknown error')}")
        sys.exit(1)

def main():
    parser = argparse.ArgumentParser(description="ESP Device Pool CLI")
    
    # Global options
    parser.add_argument('--server-url', default=os.getenv('ESP_SERVER_URL'),
                      help="ESP Device Server URL (default: ESP_SERVER_URL env var)")
    
    subparsers = parser.add_subparsers(dest='command', help='Command to run')
    
    # List command
    subparsers.add_parser('list', help='List all devices')
    
    # Acquire command
    acquire_parser = subparsers.add_parser('acquire', help='Acquire a device')
    acquire_parser.add_argument('chip_type', help='Type of chip (e.g. ESP32, esp32, ESP32C3). Case insensitive.')
    acquire_parser.add_argument('--device-id', help='Specific device ID to acquire (e.g. device_1)')
    acquire_parser.add_argument('--timeout', type=int, default=30,
                            help="How long to wait for device in seconds (default: 30)")
    
    # Flash command
    flash_parser = subparsers.add_parser('flash', help='Flash firmware')
    flash_parser.add_argument('build_dir', help='Path to build directory')
    
    # Reset command
    subparsers.add_parser('reset', help='Reset device')
    
    # Monitor command
    monitor_parser = subparsers.add_parser('monitor', help='Monitor device output')
    monitor_parser.add_argument('--text', help='Expected text in output')
    monitor_parser.add_argument('--timeout', type=int, default=30,
                            help="Monitor timeout in seconds (default: 30)")
    
    # Release command
    subparsers.add_parser('release', help='Release current device')
    
    # Release all command
    release_all_parser = subparsers.add_parser('release-all', help='Release all devices')
    release_all_parser.add_argument('--force', action='store_true',
                                  help='Force release all devices')

    args = parser.parse_args()
    
    if not args.server_url:
        print("Error: ESP_SERVER_URL not set. Use --server-url or set ESP_SERVER_URL env var")
        sys.exit(1)

    commands = {
        'list': list_devices,
        'acquire': acquire_device,
        'flash': flash_app,
        'reset': reset_device,
        'monitor': monitor_device,
        'release': release_device,
        'release-all': release_all
    }

    if args.command in commands:
        commands[args.command](args)
    else:
        parser.print_help()
        sys.exit(1)

if __name__ == '__main__':
    main() 