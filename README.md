# SCP File Manager

An interactive Python tool for downloading and extracting files from remote servers via SCP/SSH.

## Features

- 🔐 **Secure Connection**: Connect to remote servers using SSH/SCP with password or key-based authentication
- 🎯 **Pattern Matching**: Automatically finds files matching `mess*`, `message`, and `message.*` patterns
- 📦 **Auto Extraction**: Automatically extracts `.gz`, `.tar.gz`, and `.tgz` files
- 📁 **Organized Storage**: Creates timestamped local folders for each download session
- ⚙️ **Configurable**: Separate configuration file for servers and module paths
- 🖥️ **Interactive Menu**: Easy-to-use text-based menu for server and module selection

## Installation

1. **Clone or download this project**

2. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## Configuration

Edit `config.json` to configure your servers and modules:

### Server Configuration

```json
{
  "scp_servers": [
    {
      "name": "Production Server",
      "host": "192.168.1.100",
      "port": 22,
      "username": "admin",
      "password": "",
      "key_file": "/path/to/private/key"
    }
  ]
}
```

**Authentication Options**:
- Leave `password` empty to be prompted at runtime
- Provide `key_file` path for key-based authentication
- If both are empty, you'll be prompted for password

### Module Configuration

Define your log paths for different modules:

```json
{
  "modules": {
    "bbu": "/var/log/bbu",
    "rru": "/var/log/rru",
    "du": "/var/log/du",
    "cu": "/var/log/cu"
  }
}
```

### Local Download Path

```json
{
  "local_download_base": "./downloads"
}
```

Files will be downloaded to timestamped folders like: `./downloads/20260208_143052/`

## Usage

1. **Run the application**:
   ```bash
   python scp_manager.py
   ```

2. **Follow the interactive prompts**:
   - Select an SCP server from the list
   - Choose a module (bbu, rru, etc.)
   - Review the matched files
   - Confirm the download

3. **The tool will**:
   - Connect to the selected server
   - Search for files matching the patterns
   - Download matched files to a timestamped folder
   - Automatically extract any `.gz` archives
   - Display a summary of the operation

## File Patterns

The tool searches for files matching these patterns:
- `mess*` - Any file starting with "mess"
- `message` - Exact match for "message"
- `message.*` - Files like `message.1`, `message.2`, `message.txt`, etc.

## Example Session

```
==================================================
SCP File Manager
==================================================

Available Servers:
----------------------------------------
1. Production Server (192.168.1.100)
2. Test Server (192.168.1.101)

Select server (1-2) or 'q' to quit: 1

Available Modules:
----------------------------------------
1. bbu -> /var/log/bbu
2. rru -> /var/log/rru
3. du -> /var/log/du

Select module (1-3) or 'q' to quit: 1

Connecting to Production Server (192.168.1.100)...
✓ Connected successfully!

Scanning remote path: /var/log/bbu
Looking for files matching: mess*, message, message.*

Found 3 matching file(s):
  - message.1
  - message.2.gz
  - mess_log.txt

Proceed with download? (y/n): y

Local download folder: ./downloads/20260208_143052

Downloading 3 file(s)...
  Downloading message.1...
  ✓ message.1 downloaded
  Downloading message.2.gz...
  ✓ message.2.gz downloaded
  Downloading mess_log.txt...
  ✓ mess_log.txt downloaded

Extracting compressed files...
  Extracting message.2.gz (gzip)...
  ✓ Extracted to message.2

==================================================
Operation completed successfully!
Files downloaded to: ./downloads/20260208_143052
==================================================
```

## Security Notes

- ⚠️ **Never commit** `config.json` with passwords to version control
- 🔑 Use SSH key authentication when possible
- 🔒 Ensure `config.json` has appropriate file permissions (600 on Unix systems)
- 📝 Consider using environment variables for sensitive data

## Troubleshooting

**Connection Issues**:
- Verify server host/port are correct
- Check firewall settings
- Ensure SSH service is running on the remote server

**Authentication Errors**:
- Verify username and password/key
- For key files, ensure proper permissions (600 on Unix)
- Test SSH connection manually: `ssh user@host`

**File Not Found**:
- Verify the module path exists on the remote server
- Check file permissions on the remote directory

## Requirements

- Python 3.6+
- paramiko library
- Network access to remote servers
- SSH/SCP enabled on remote servers

## License

This project is provided as-is for educational and practical use.
