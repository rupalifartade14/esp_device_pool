from setuptools import setup, find_packages
import os

# Read the README file for long description
def read_readme():
    with open("README.md", "r", encoding="utf-8") as fh:
        return fh.read()

# Read requirements
def read_requirements():
    with open("requirements.txt", "r", encoding="utf-8") as fh:
        return [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="esp_device_pool",
    version="0.1.0",
    author="Rupali Fartade",
    author_email="rupalifartade14@gmail.com",
    description="Python client for ESP Device Server",
    long_description=read_readme(),
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/esp_device_pool",
    project_urls={
        "Bug Tracker": "https://github.com/yourusername/esp_device_pool/issues",
        "Documentation": "https://github.com/yourusername/esp_device_pool#readme",
        "Source Code": "https://github.com/yourusername/esp_device_pool",
    },
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.7",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Software Development :: Testing",
        "Topic :: System :: Hardware",
    ],
    keywords=["esp32", "esp8266", "device-management", "firmware", "testing"],
    python_requires=">=3.7",
    install_requires=read_requirements(),
    extras_require={
        "dev": [
            "pytest>=6.0",
            "pytest-cov>=2.10",
            "black>=21.0",
            "flake8>=3.8",
            "mypy>=0.800",
        ],
        "test": [
            "pytest>=6.0",
            "pytest-cov>=2.10",
        ],
    },
    entry_points={
        'console_scripts': [
            'esp-device-pool=esp_device_pool.__main__:main',
        ],
    },
    include_package_data=True,
    zip_safe=False,
) 