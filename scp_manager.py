#!/usr/bin/env python3
"""
SCP File Manager - Interactive tool for downloading and extracting files from remote servers
"""

import os
import json
import paramiko
import gzip
import tarfile
import shutil
from datetime import datetime
from pathlib import Path
import fnmatch


class SCPFileManager:
    def __init__(self, config_file='config.json'):
        """Initialize the SCP File Manager with configuration"""
        self.config_file = config_file
        self.config = self.load_config()
        self.ssh_client = None
        self.sftp_client = None
        
    def load_config(self):
        """Load configuration from JSON file"""
        try:
            with open(self.config_file, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"Error: Configuration file '{self.config_file}' not found!")
            exit(1)
        except json.JSONDecodeError:
            print(f"Error: Invalid JSON in '{self.config_file}'!")
            exit(1)
    
    def display_menu(self):
        """Display the main interactive menu"""
        print("\n" + "="*50)
        print("SCP File Manager")
        print("="*50)
        
    def choose_server(self):
        """Display server selection menu and return selected server"""
        servers = self.config.get('scp_servers', [])
        
        if not servers:
            print("Error: No servers configured!")
            return None
        
        print("\nAvailable Servers:")
        print("-" * 40)
        for idx, server in enumerate(servers, 1):
            print(f"{idx}. {server['name']} ({server['host']})")
        
        while True:
            try:
                choice = input(f"\nSelect server (1-{len(servers)}) or 'q' to quit: ").strip()
                if choice.lower() == 'q':
                    return None
                choice_idx = int(choice) - 1
                if 0 <= choice_idx < len(servers):
                    return servers[choice_idx]
                else:
                    print(f"Invalid choice! Please enter a number between 1 and {len(servers)}")
            except ValueError:
                print("Invalid input! Please enter a number or 'q'")
    
    def choose_module(self):
        """Display module selection menu and return selected module path"""
        modules = self.config.get('modules', {})
        
        if not modules:
            print("Error: No modules configured!")
            return None, None
        
        print("\nAvailable Modules:")
        print("-" * 40)
        module_list = list(modules.items())
        for idx, (module_name, module_path) in enumerate(module_list, 1):
            print(f"{idx}. {module_name} -> {module_path}")
        
        while True:
            try:
                choice = input(f"\nSelect module (1-{len(modules)}) or 'q' to quit: ").strip()
                if choice.lower() == 'q':
                    return None, None
                choice_idx = int(choice) - 1
                if 0 <= choice_idx < len(module_list):
                    module_name, module_path = module_list[choice_idx]
                    return module_name, module_path
                else:
                    print(f"Invalid choice! Please enter a number between 1 and {len(modules)}")
            except ValueError:
                print("Invalid input! Please enter a number or 'q'")
    
    def connect_to_server(self, server):
        """Establish SSH/SFTP connection to the server"""
        try:
            print(f"\nConnecting to {server['name']} ({server['host']})...")
            
            self.ssh_client = paramiko.SSHClient()
            self.ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            
            # Connect using password or key file
            if server.get('key_file') and os.path.exists(server['key_file']):
                self.ssh_client.connect(
                    hostname=server['host'],
                    port=server['port'],
                    username=server['username'],
                    key_filename=server['key_file']
                )
            else:
                password = server.get('password')
                if not password:
                    password = input(f"Enter password for {server['username']}@{server['host']}: ")
                
                self.ssh_client.connect(
                    hostname=server['host'],
                    port=server['port'],
                    username=server['username'],
                    password=password
                )
            
            self.sftp_client = self.ssh_client.open_sftp()
            print("✓ Connected successfully!")
            return True
            
        except Exception as e:
            print(f"✗ Connection failed: {e}")
            return False
    
    def expand_wildcard_path(self, remote_path):
        """Expand wildcards in remote path to get all matching directories"""
        try:
            # If path contains wildcard
            if '*' in remote_path:
                # Split path into base and pattern parts
                parts = remote_path.rstrip('/').split('/')
                base_parts = []
                wildcard_idx = None
                
                for idx, part in enumerate(parts):
                    if '*' in part:
                        wildcard_idx = idx
                        break
                    base_parts.append(part)
                
                if wildcard_idx is None:
                    return [remote_path]
                
                base_path = '/'.join(base_parts) if base_parts else '/'
                pattern = parts[wildcard_idx]
                
                # List directories in base path
                dirs = self.sftp_client.listdir(base_path)
                matched_dirs = []
                
                for d in dirs:
                    if fnmatch.fnmatch(d, pattern):
                        # Check if it's a directory
                        try:
                            full_path = f"{base_path}/{d}"
                            stat = self.sftp_client.stat(full_path)
                            import stat as stat_module
                            if stat_module.S_ISDIR(stat.st_mode):
                                # Append remaining path parts if any
                                remaining = '/'.join(parts[wildcard_idx+1:]) if len(parts) > wildcard_idx+1 else ''
                                if remaining:
                                    matched_dirs.append(f"{full_path}/{remaining}")
                                else:
                                    matched_dirs.append(full_path)
                        except:
                            pass
                
                return matched_dirs if matched_dirs else [remote_path]
            else:
                return [remote_path]
                
        except Exception as e:
            print(f"Error expanding wildcard path: {e}")
            return [remote_path]
    
    def list_remote_files(self, remote_path):
        """List files in remote directory matching our patterns"""
        try:
            # File patterns to match
            patterns = ['mess*', 'message', 'message.*']
            
            files = self.sftp_client.listdir(remote_path)
            matched_files = []
            
            for file in files:
                for pattern in patterns:
                    if fnmatch.fnmatch(file, pattern):
                        matched_files.append(file)
                        break
            
            return matched_files
            
        except Exception as e:
            print(f"Error listing remote files: {e}")
            return []
    
    def create_local_folder(self, server_name, module_name):
        """Create local folder with date and time stamp, server name, and module name"""
        base_path = self.config.get('local_download_base', './downloads')
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        folder_name = f"{timestamp}_{server_name}_{module_name}"
        local_folder = os.path.join(base_path, folder_name)
        
        Path(local_folder).mkdir(parents=True, exist_ok=True)
        return local_folder
    
    def download_files(self, remote_path, local_folder, files):
        """Download files from remote server"""
        downloaded_files = []
        
        print(f"\nDownloading {len(files)} file(s)...")
        for file in files:
            try:
                remote_file = f"{remote_path}/{file}"
                local_file = os.path.join(local_folder, file)
                
                print(f"  Downloading {file}...")
                self.sftp_client.get(remote_file, local_file)
                downloaded_files.append(local_file)
                print(f"  ✓ {file} downloaded")
                
            except Exception as e:
                print(f"  ✗ Failed to download {file}: {e}")
        
        return downloaded_files
    
    def extract_gz_files(self, local_folder, files):
        """Extract .gz files (both gzip and tar.gz)"""
        print("\nExtracting compressed files...")
        
        for file_path in files:
            if file_path.endswith('.tar.gz') or file_path.endswith('.tgz'):
                try:
                    print(f"  Extracting {os.path.basename(file_path)} (tar.gz)...")
                    with tarfile.open(file_path, 'r:gz') as tar:
                        tar.extractall(path=local_folder)
                    print(f"  ✓ Extracted successfully")
                    
                    # Optionally remove the archive
                    # os.remove(file_path)
                    
                except Exception as e:
                    print(f"  ✗ Failed to extract {file_path}: {e}")
                    
            elif file_path.endswith('.gz'):
                try:
                    print(f"  Extracting {os.path.basename(file_path)} (gzip)...")
                    output_file = file_path[:-3]  # Remove .gz extension
                    
                    with gzip.open(file_path, 'rb') as f_in:
                        with open(output_file, 'wb') as f_out:
                            shutil.copyfileobj(f_in, f_out)
                    
                    print(f"  ✓ Extracted to {os.path.basename(output_file)}")
                    
                    # Optionally remove the archive
                    # os.remove(file_path)
                    
                except Exception as e:
                    print(f"  ✗ Failed to extract {file_path}: {e}")
    
    def merge_log_files(self, local_folder, server_name, module_name):
        """Merge log files from subdirectories into a single file sorted by timestamp"""
        try:
            print("\nMerging log files by timestamp...")
            
            # Collect all log entries with timestamps
            all_entries = []
            
            # Recursively find all message files
            for root, dirs, files in os.walk(local_folder):
                for file in files:
                    if file.startswith('message') and not file.endswith('.gz'):
                        file_path = os.path.join(root, file)
                        print(f"  Reading {file_path}...")
                        
                        try:
                            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                                for line in f:
                                    line = line.strip()
                                    if line:
                                        # Extract timestamp from line (ISO format at start)
                                        # Format: 2026-02-08T00:23:37.697576+00:00
                                        if len(line) > 32 and line[0:4].isdigit():
                                            try:
                                                timestamp_str = line[:32]
                                                # Store tuple: (timestamp, source_folder, line)
                                                source = os.path.basename(root) if root != local_folder else 'root'
                                                all_entries.append((timestamp_str, source, line))
                                            except:
                                                # If timestamp parsing fails, add without timestamp
                                                all_entries.append(('', '', line))
                        except Exception as e:
                            print(f"  ✗ Error reading {file_path}: {e}")
            
            if not all_entries:
                print("  No log entries found to merge.")
                return
            
            # Sort entries by timestamp
            print(f"  Sorting {len(all_entries)} log entries by timestamp...")
            all_entries.sort(key=lambda x: x[0])
            
            # Write merged file with timestamp, server and module name
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            merged_filename = f"merged_logs_{timestamp}_{server_name}_{module_name}.log"
            merged_file = os.path.join(local_folder, merged_filename)
            print(f"  Writing merged file: {merged_file}")
            
            with open(merged_file, 'w', encoding='utf-8') as f:
                for timestamp, source, line in all_entries:
                    f.write(f"{line}\n")
            
            print(f"  ✓ Merged {len(all_entries)} log entries into {merged_filename}")
            
        except Exception as e:
            print(f"  ✗ Failed to merge log files: {e}")
    
    def disconnect(self):
        """Close SSH/SFTP connections"""
        if self.sftp_client:
            self.sftp_client.close()
        if self.ssh_client:
            self.ssh_client.close()
        print("\nDisconnected from server")
    
    def run(self):
        """Main execution flow"""
        try:
            self.display_menu()
            
            # Step 1: Choose server
            server = self.choose_server()
            if not server:
                print("Operation cancelled.")
                return
            
            # Step 2: Choose module
            module_name, module_path = self.choose_module()
            if not module_name:
                print("Operation cancelled.")
                return
            
            # Step 3: Connect to server
            if not self.connect_to_server(server):
                return
            
            # Step 4: List matching files
            print(f"\nScanning remote path: {module_path}")
            
            # Expand wildcards in path (for phy/stack subdirectories)
            expanded_paths = self.expand_wildcard_path(module_path)
            
            if len(expanded_paths) > 1:
                print(f"Found {len(expanded_paths)} matching subdirectories:")
                for path in expanded_paths:
                    print(f"  - {path}")
            
            print("Looking for files matching: mess*, message, message.*")
            
            all_matched_files = {}
            for path in expanded_paths:
                matched_files = self.list_remote_files(path)
                if matched_files:
                    all_matched_files[path] = matched_files
            
            if not all_matched_files:
                print("No matching files found!")
                self.disconnect()
                return
            
            total_files = sum(len(files) for files in all_matched_files.values())
            print(f"\nFound {total_files} matching file(s):")
            for path, files in all_matched_files.items():
                if len(expanded_paths) > 1:
                    print(f"\n  In {path}:")
                for f in files:
                    print(f"    - {f}")
            
            # Confirm download
            confirm = input("\nProceed with download? (y/n): ").strip().lower()
            if confirm != 'y':
                print("Download cancelled.")
                self.disconnect()
                return
            
            # Step 5: Create local folder with server name and module name
            local_folder = self.create_local_folder(server['name'], module_name)
            print(f"\nLocal download folder: {local_folder}")
            
            # Step 6: Download files from all matching paths
            downloaded_files = []
            for path, files in all_matched_files.items():
                # Create subfolder if multiple paths
                if len(expanded_paths) > 1:
                    subfolder_name = path.rstrip('/').split('/')[-1]
                    download_folder = os.path.join(local_folder, subfolder_name)
                    Path(download_folder).mkdir(parents=True, exist_ok=True)
                else:
                    download_folder = local_folder
                
                print(f"\nDownloading from {path}:")
                files_downloaded = self.download_files(path, download_folder, files)
                downloaded_files.extend(files_downloaded)
            
            # Step 7: Extract .gz files
            if downloaded_files:
                gz_files = [f for f in downloaded_files if f.endswith('.gz') or f.endswith('.tgz')]
                if gz_files:
                    self.extract_gz_files(local_folder, gz_files)
            
            # Step 8: Merge log files by timestamp
            self.merge_log_files(local_folder, server['name'], module_name)
            
            # Summary
            print("\n" + "="*50)
            print("Operation completed successfully!")
            print(f"Files downloaded to: {local_folder}")
            print(f"Check merged logs file in the folder (merged_logs_*_{server['name']}_{module_name}.log)")
            print("="*50)
            
            # Disconnect
            self.disconnect()
            
        except KeyboardInterrupt:
            print("\n\nOperation interrupted by user.")
            self.disconnect()
        except Exception as e:
            print(f"\nUnexpected error: {e}")
            self.disconnect()


def main():
    """Entry point"""
    manager = SCPFileManager()
    manager.run()


if __name__ == '__main__':
    main()
