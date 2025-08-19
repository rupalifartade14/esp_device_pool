#!/bin/bash

export ESP_SERVER_URL="<ESP_SERVER_URL>"  # Change this to your server's URL
export REQUIRED_CHIP="ESP32"
export EXPECTED_OUTPUT="Hello world!"
export MONITOR_TIMEOUT=30
export DEVICE_REQUEST_TIMEOUT=300

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${GREEN}Setting up...${NC}"

# Check if we're in the right directory structure
if [ ! -f "../esp_device_pool/setup.py" ]; then
    echo -e "${RED}Error: setup.py not found in ../esp_device_pool/. Make sure you're in the right directory.${NC}"
    exit 1
fi

# Install the client package from local directory
echo "Installing ESP Device Pool from local directory..."
pip install -e ../esp_device_pool/

# Make sure we have ESP-IDF
if [ -z "$IDF_PATH" ]; then
    echo -e "${RED}Error: IDF_PATH not set. Please install ESP-IDF and run 'source export.sh' first${NC}"
    exit 1
fi

echo -e "${GREEN}Building example...${NC}"
cd $IDF_PATH/examples/get-started/hello_world
idf.py set-target ${REQUIRED_CHIP}
idf.py build
export BUILD_DIR=$IDF_PATH/examples/get-started/hello_world/build

echo -e "${GREEN}Running test...${NC}"
cd -  # Go back to previous directory

# Run the test commands
echo -e "\n${GREEN}1. Acquiring device...${NC}"
python3 -m esp_device_pool acquire ${REQUIRED_CHIP} --timeout ${DEVICE_REQUEST_TIMEOUT}

echo -e "\n${GREEN}2. Flashing firmware...${NC}"
python3 -m esp_device_pool flash ${BUILD_DIR}

echo -e "\n${GREEN}3. Resetting device...${NC}"
python3 -m esp_device_pool reset

echo -e "\n${GREEN}4. Monitoring output...${NC}"
python3 -m esp_device_pool monitor --timeout ${MONITOR_TIMEOUT}

echo -e "\n${GREEN}Cleaning up...${NC}"
python3 -m esp_device_pool release || python3 -m esp_device_pool release-all --force

echo -e "\n${GREEN}Test completed successfully!${NC}" 
