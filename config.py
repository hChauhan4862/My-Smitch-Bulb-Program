# Configuration settings for Smitch API

SCAN_TIMEOUT = 10  # seconds for device discovery
COMMAND_TIMEOUT = 3  # seconds for command execution
SCAN_THREADS = 30  # concurrent threads for network scanning
DEFAULT_PORT = 80  # bulb communication port
API_PORT = 9092  # FastAPI server port
API_HOST = "0.0.0.0"

# Network settings
DEFAULT_NETWORK = "192.168.1.0/24"  # default network to scan