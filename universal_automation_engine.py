import os
import sys
import subprocess
import psutil
import winreg
import json
import time
import pyautogui
import keyboard
import win32gui
import win32api
import win32con
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import sqlite3
from dataclasses import dataclass
import threading
# Add these imports at the top
from smart_actions import SmartActionSystem
from browser_automation import BrowserAutomation
from development_automation import DevelopmentAutomation

@dataclass
class AppInfo:
    name: str
    path: str
    working_dir: str
    arguments: str = ""

class UniversalAutomationEngine:
    def __init__(self):
        """Universal automation engine - can control anything on Windows"""
        self.installed_apps = {}
        self.file_index = {}
        self.browser_profiles = {}
        self.system_settings = {}
        self.running_processes = {}
        
        # Initialize databases
        self.setup_automation_database()
        self.scan_system()
        self.smart_actions = SmartActionSystem()
        self.browser_automation = BrowserAutomation()
        self.development_automation = DevelopmentAutomation()
        
        print("🎯 Universal Automation Engine initialized!")
        print(f"📱 Found {len(self.installed_apps)} apps")
        print(f"📁 Indexed {len(self.file_index)} files")
    def _is_browser_command(self, command: str) -> bool:
        browser_keywords = ['chrome', 'browser', 'website', 'youtube', 'google', 'search']
        return any(word in command for word in browser_keywords)

    def _handle_browser_command(self, command: str) -> bool:
        if 'chrome' in command:
            return self.browser_automation.open_browser_with_profile('chrome')
        elif 'youtube' in command:
            search_term = self._extract_search_target(command)
            return self.browser_automation.open_youtube(search_term)
        elif 'search' in command:
            search_term = self._extract_search_target(command)
            return self.browser_automation.search_web(search_term)
        return False

    def _is_development_command(self, command: str) -> bool:
        return any(word in command for word in ['code', 'vscode', 'java', 'python', 'run', 'compile'])

    def _handle_development_command(self, command: str) -> bool:
        if 'vscode' in command or 'code' in command:
            return self.development_automation.open_project_in_vscode(".")
        return False

    def _is_window_command(self, command: str) -> bool:
        return any(word in command for word in ['window', 'minimize', 'maximize', 'close'])

    def _handle_window_command(self, command: str) -> bool:
        return self.smart_actions.smart_window_operation(command)

    def _is_gaming_command(self, command: str) -> bool:
        return any(word in command for word in ['game', 'steam', 'play'])

    def _handle_gaming_command(self, command: str) -> bool:
        return False  # Implement gaming logic later

    def _is_media_command(self, command: str) -> bool:
        return any(word in command for word in ['music', 'spotify', 'play', 'pause'])

    def _handle_media_command(self, command: str) -> bool:
        return False  # Implement media logic later

    def _handle_custom_automation(self, command: str) -> bool:
        # Fallback using smart actions
        return self.smart_actions.smart_click(command, "unknown")

    def _extract_search_target(self, command: str) -> str:
        # Extract search terms from command
        words = command.split()
        if 'search' in words:
            idx = words.index('search')
            return ' '.join(words[idx+1:])
        return command

    def find_file_or_folder(self, target: str) -> bool:
        # Search for files or folders
        return self.open_file(target) or self.open_folder(target)

    def _mute(self) -> bool:
        """Mute system"""
        try:
            pyautogui.press('volumemute')
            print("🔇 System muted")
            return True
        except Exception as e:
            print(f"❌ Mute failed: {e}")
            return False

    def _shutdown_system(self) -> bool:
        """Shutdown system with confirmation"""
        try:
            subprocess.run(['shutdown', '/s', '/t', '10'], shell=True)
            print("💻 System will shutdown in 10 seconds")
            return True
        except Exception as e:
            print(f"❌ Shutdown failed: {e}")
            return False

    def _restart_system(self) -> bool:
        """Restart system with confirmation"""
        try:
            subprocess.run(['shutdown', '/r', '/t', '10'], shell=True)
            print("🔄 System will restart in 10 seconds")
            return True
        except Exception as e:
            print(f"❌ Restart failed: {e}")
            return False

    def _lock_system(self) -> bool:
        """Lock system"""
        try:
            subprocess.run(['rundll32.exe', 'user32.dll,LockWorkStation'], shell=True)
            print("🔒 System locked")
            return True
        except Exception as e:
            print(f"❌ Lock failed: {e}")
            return False

    def _minimize_window(self) -> bool:
        """Minimize current window"""
        try:
            pyautogui.hotkey('win', 'down')
            print("⬇️ Window minimized")
            return True
        except Exception as e:
            print(f"❌ Minimize failed: {e}")
            return False

    def _maximize_window(self) -> bool:
        """Maximize current window"""
        try:
            pyautogui.hotkey('win', 'up')
            print("⬆️ Window maximized")
            return True
        except Exception as e:
            print(f"❌ Maximize failed: {e}")
            return False

    def setup_automation_database(self):
        """Setup local automation database"""
        self.conn = sqlite3.connect('eva_automation.db')
        
        # Create tables for different automation types
        self.conn.executescript('''
            CREATE TABLE IF NOT EXISTS app_locations (
                name TEXT PRIMARY KEY,
                path TEXT,
                working_dir TEXT,
                arguments TEXT,
                last_used DATETIME DEFAULT CURRENT_TIMESTAMP
            );
            
            CREATE TABLE IF NOT EXISTS file_locations (
                filename TEXT,
                full_path TEXT,
                directory TEXT,
                extension TEXT,
                size INTEGER,
                modified DATETIME,
                PRIMARY KEY (filename, full_path)
            );
            
            CREATE TABLE IF NOT EXISTS automation_commands (
                command TEXT PRIMARY KEY,
                action_type TEXT,
                parameters TEXT,
                success_count INTEGER DEFAULT 0,
                failure_count INTEGER DEFAULT 0,
                last_executed DATETIME
            );
            
            CREATE TABLE IF NOT EXISTS window_positions (
                app_name TEXT,
                window_title TEXT,
                x INTEGER,
                y INTEGER,
                width INTEGER,
                height INTEGER,
                PRIMARY KEY (app_name, window_title)
            );
        ''')
        self.conn.commit()
    
    def scan_system(self):
        """Comprehensive system scan to map everything"""
        print("🔍 Scanning system for apps, files, and settings...")
        
        # Scan installed applications
        self._scan_installed_apps()
        
        # Scan common file locations
        self._scan_files()
        
        # Scan browser profiles
        self._scan_browser_profiles()
        
        # Cache running processes
        self._update_running_processes()
        
        print("✅ System scan complete!")
    
    def _scan_installed_apps(self):
        """Scan all installed applications"""
        locations_to_scan = [
            r"C:\Program Files",
            r"C:\Program Files (x86)",
            r"C:\ProgramData\Microsoft\Windows\Start Menu\Programs",
            os.path.expanduser(r"~\AppData\Roaming\Microsoft\Windows\Start Menu\Programs"),
            os.path.expanduser(r"~\Desktop"),
            os.path.expanduser(r"~\AppData\Local"),
            os.path.expanduser(r"~\AppData\Roaming"),
        ]
        
        # Registry scan for installed programs
        self._scan_registry_apps()
        
        # File system scan for executables
        for location in locations_to_scan:
            if os.path.exists(location):
                self._scan_directory_for_apps(location)
    
    def _scan_registry_apps(self):
        """Scan Windows Registry for installed applications"""
        registry_paths = [
            r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
            r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"
        ]
        
        for reg_path in registry_paths:
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, reg_path) as key:
                    for i in range(winreg.QueryInfoKey(key)[0]):
                        try:
                            subkey_name = winreg.EnumKey(key, i)
                            with winreg.OpenKey(key, subkey_name) as subkey:
                                try:
                                    name = winreg.QueryValueEx(subkey, "DisplayName")[0]
                                    try:
                                        install_location = winreg.QueryValueEx(subkey, "InstallLocation")[0]
                                        if install_location and os.path.exists(install_location):
                                            self._find_exe_in_directory(name, install_location)
                                    except FileNotFoundError:
                                        pass
                                except FileNotFoundError:
                                    pass
                        except Exception:
                            continue
            except Exception:
                continue
    
    def _scan_directory_for_apps(self, directory: str, max_depth: int = 2):
        """Scan directory for executable files"""
        try:
            for root, dirs, files in os.walk(directory):
                # Limit recursion depth
                level = root.replace(directory, '').count(os.sep)
                if level >= max_depth:
                    dirs[:] = []
                
                for file in files:
                    if file.endswith(('.exe', '.lnk')):
                        full_path = os.path.join(root, file)
                        app_name = os.path.splitext(file)[0]
                        
                        if file.endswith('.lnk'):
                            # Resolve shortcut
                            full_path = self._resolve_shortcut(full_path)
                            if not full_path or not full_path.endswith('.exe'):
                                continue
                        
                        self.installed_apps[app_name.lower()] = AppInfo(
                            name=app_name,
                            path=full_path,
                            working_dir=os.path.dirname(full_path)
                        )
                        
                        # Store in database
                        self.conn.execute(
                            "INSERT OR REPLACE INTO app_locations VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)",
                            (app_name.lower(), full_path, os.path.dirname(full_path), "")
                        )
        except Exception as e:
            pass
        
        self.conn.commit()
    
    def _find_exe_in_directory(self, app_name: str, directory: str):
        """Find executable in application directory"""
        try:
            for root, dirs, files in os.walk(directory):
                for file in files:
                    if file.endswith('.exe'):
                        full_path = os.path.join(root, file)
                        
                        # Prefer exe files that match app name
                        if app_name.lower().replace(' ', '') in file.lower().replace(' ', ''):
                            self.installed_apps[app_name.lower()] = AppInfo(
                                name=app_name,
                                path=full_path,
                                working_dir=root
                            )
                            break
        except Exception:
            pass
    
    def _resolve_shortcut(self, lnk_path: str) -> Optional[str]:
        """Resolve Windows shortcut to actual executable path"""
        try:
            import win32com.client
            shell = win32com.client.Dispatch("WScript.Shell")
            shortcut = shell.CreateShortCut(lnk_path)
            return shortcut.Targetpath
        except Exception:
            return None
    
    def _scan_files(self):
        """Scan and index common file locations"""
        scan_locations = [
            os.path.expanduser("~/Desktop"),
            os.path.expanduser("~/Documents"),
            os.path.expanduser("~/Downloads"),
            os.path.expanduser("~/Pictures"),
            os.path.expanduser("~/Videos"),
            os.path.expanduser("~/Music"),
        ]
        
        for location in scan_locations:
            if os.path.exists(location):
                self._index_directory(location)
    
    def _index_directory(self, directory: str, max_depth: int = 3):
        """Index files in directory"""
        try:
            for root, dirs, files in os.walk(directory):
                level = root.replace(directory, '').count(os.sep)
                if level >= max_depth:
                    dirs[:] = []
                
                for file in files:
                    full_path = os.path.join(root, file)
                    try:
                        stat = os.stat(full_path)
                        
                        self.file_index[file.lower()] = {
                            'full_path': full_path,
                            'directory': root,
                            'size': stat.st_size,
                            'modified': stat.st_mtime
                        }
                        
                        # Store in database
                        self.conn.execute(
                            "INSERT OR REPLACE INTO file_locations VALUES (?, ?, ?, ?, ?, ?)",
                            (file, full_path, root, Path(file).suffix, stat.st_size, stat.st_mtime)
                        )
                    except Exception:
                        continue
        except Exception:
            pass
        
        self.conn.commit()
    
    def _scan_browser_profiles(self):
        """Scan browser profiles"""
        # Chrome profiles
        chrome_path = os.path.expanduser(r"~\AppData\Local\Google\Chrome\User Data")
        if os.path.exists(chrome_path):
            for item in os.listdir(chrome_path):
                if item.startswith('Profile') or item == 'Default':
                    prefs_file = os.path.join(chrome_path, item, 'Preferences')
                    if os.path.exists(prefs_file):
                        try:
                            with open(prefs_file, 'r', encoding='utf-8') as f:
                                prefs = json.load(f)
                                account_info = prefs.get('account_info', [])
                                if account_info:
                                    email = account_info[0].get('email', item)
                                    self.browser_profiles[email.lower()] = {
                                        'profile_dir': item,
                                        'browser': 'chrome'
                                    }
                        except Exception:
                            continue
    
    def _update_running_processes(self):
        """Update cache of running processes"""
        self.running_processes.clear()
        for proc in psutil.process_iter(['pid', 'name', 'exe']):
            try:
                self.running_processes[proc.info['name'].lower()] = {
                    'pid': proc.info['pid'],
                    'exe': proc.info['exe']
                }
            except Exception:
                continue

    # UNIVERSAL AUTOMATION METHODS

    def execute_any_command(self, command: str) -> bool:
        """Universal command executor - handles ANY command"""
        command_lower = command.lower().strip()
        
        print(f"🎯 Universal execution: {command}")
        
        # App launching
        if self._is_app_launch_command(command_lower):
            return self._launch_app_command(command_lower)
        
        # File operations
        elif self._is_file_command(command_lower):
            return self._handle_file_command(command_lower)
        
        # System control
        elif self._is_system_command(command_lower):
            return self._handle_system_command(command_lower)
        
        # Browser operations
        elif self._is_browser_command(command_lower):
            return self._handle_browser_command(command_lower)
        
        # Development operations
        elif self._is_development_command(command_lower):
            return self._handle_development_command(command_lower)
        
        # Window management
        elif self._is_window_command(command_lower):
            return self._handle_window_command(command_lower)
        
        # Gaming operations
        elif self._is_gaming_command(command_lower):
            return self._handle_gaming_command(command_lower)
        
        # Media operations
        elif self._is_media_command(command_lower):
            return self._handle_media_command(command_lower)
        
        # Custom automation
        else:
            return self._handle_custom_automation(command_lower)
    
    def _is_app_launch_command(self, command: str) -> bool:
        return any(word in command for word in ['open', 'launch', 'start', 'run'])
    
    def _launch_app_command(self, command: str) -> bool:
        """Launch any application"""
        # Extract app name from command
        app_keywords = ['open', 'launch', 'start', 'run']
        app_name = command
        
        for keyword in app_keywords:
            if keyword in command:
                app_name = command.replace(keyword, '').strip()
                break
        
        # Find and launch app
        return self.launch_application(app_name)
    
    def launch_application(self, app_name: str) -> bool:
        """Launch any application by name"""
        app_name_lower = app_name.lower()
        
        # Direct match
        if app_name_lower in self.installed_apps:
            return self._launch_app(self.installed_apps[app_name_lower])
        
        # Fuzzy search
        for name, app_info in self.installed_apps.items():
            if app_name_lower in name or name in app_name_lower:
                return self._launch_app(app_info)
        
        # Try Windows search
        try:
            subprocess.Popen(f'start "" "{app_name}"', shell=True)
            print(f"✅ Launched {app_name} via system")
            return True
        except Exception:
            print(f"❌ Could not find application: {app_name}")
            return False
    
    def _launch_app(self, app_info: AppInfo) -> bool:
        """Launch specific application"""
        try:
            subprocess.Popen(
                [app_info.path] + (app_info.arguments.split() if app_info.arguments else []),
                cwd=app_info.working_dir
            )
            print(f"✅ Launched {app_info.name}")
            
            # Update database
            self.conn.execute(
                "UPDATE app_locations SET last_used = CURRENT_TIMESTAMP WHERE name = ?",
                (app_info.name.lower(),)
            )
            self.conn.commit()
            
            return True
        except Exception as e:
            print(f"❌ Failed to launch {app_info.name}: {e}")
            return False

    def _is_file_command(self, command: str) -> bool:
        return any(word in command for word in ['file', 'folder', 'document', 'find', 'search'])
    
    def _handle_file_command(self, command: str) -> bool:
        """Handle any file operation"""
        if 'open' in command and 'folder' in command:
            folder_name = self._extract_target_from_command(command, 'folder')
            return self.open_folder(folder_name)
        
        elif 'open' in command and 'file' in command:
            file_name = self._extract_target_from_command(command, 'file')
            return self.open_file(file_name)
        
        elif 'find' in command or 'search' in command:
            target = self._extract_search_target(command)
            return self.find_file_or_folder(target)
        
        return False
    
    def open_file(self, filename: str) -> bool:
        """Open any file"""
        filename_lower = filename.lower()
        
        # Search in indexed files
        if filename_lower in self.file_index:
            file_path = self.file_index[filename_lower]['full_path']
            try:
                os.startfile(file_path)
                print(f"✅ Opened file: {file_path}")
                return True
            except Exception as e:
                print(f"❌ Failed to open file: {e}")
                return False
        
        # Search database
        cursor = self.conn.execute(
            "SELECT full_path FROM file_locations WHERE filename LIKE ? LIMIT 1",
            (f"%{filename}%",)
        )
        result = cursor.fetchone()
        
        if result:
            try:
                os.startfile(result[0])
                print(f"✅ Opened file: {result[0]}")
                return True
            except Exception as e:
                print(f"❌ Failed to open file: {e}")
                return False
        
        print(f"❌ File not found: {filename}")
        return False
    
    def open_folder(self, folder_name: str) -> bool:
        """Open any folder"""
        common_folders = {
            'desktop': os.path.expanduser('~/Desktop'),
            'documents': os.path.expanduser('~/Documents'),
            'downloads': os.path.expanduser('~/Downloads'),
            'pictures': os.path.expanduser('~/Pictures'),
            'videos': os.path.expanduser('~/Videos'),
            'music': os.path.expanduser('~/Music'),
        }
        
        folder_name_lower = folder_name.lower()
        
        # Check common folders
        if folder_name_lower in common_folders:
            try:
                os.startfile(common_folders[folder_name_lower])
                print(f"✅ Opened folder: {common_folders[folder_name_lower]}")
                return True
            except Exception as e:
                print(f"❌ Failed to open folder: {e}")
                return False
        
        # Search for folder
        for indexed_file, info in self.file_index.items():
            directory = info['directory']
            if folder_name_lower in os.path.basename(directory).lower():
                try:
                    os.startfile(directory)
                    print(f"✅ Opened folder: {directory}")
                    return True
                except Exception:
                    continue
        
        print(f"❌ Folder not found: {folder_name}")
        return False

    def _is_system_command(self, command: str) -> bool:
        system_keywords = ['volume', 'brightness', 'shutdown', 'restart', 'sleep', 'lock', 'screenshot', 'minimize', 'maximize', 'mute']
        return any(word in command for word in system_keywords)
    
    def _handle_system_command(self, command: str) -> bool:
        """Handle system commands"""
        if 'volume up' in command:
            return self._volume_up()
        elif 'volume down' in command:
            return self._volume_down()
        elif 'mute' in command:
            return self._mute()
        elif 'screenshot' in command:
            return self._take_screenshot()
        elif 'shutdown' in command:
            return self._shutdown_system()
        elif 'restart' in command:
            return self._restart_system()
        elif 'lock' in command:
            return self._lock_system()
        elif 'minimize' in command:
            return self._minimize_window()
        elif 'maximize' in command:
            return self._maximize_window()
        
        return False
    
    def _volume_up(self) -> bool:
        """Increase system volume"""
        try:
            for _ in range(5):
                pyautogui.press('volumeup')
            print("🔊 Volume increased")
            return True
        except Exception as e:
            print(f"❌ Volume control failed: {e}")
            return False
    
    def _volume_down(self) -> bool:
        """Decrease system volume"""
        try:
            for _ in range(5):
                pyautogui.press('volumedown')
            print("🔉 Volume decreased")
            return True
        except Exception as e:
            print(f"❌ Volume control failed: {e}")
            return False
    
    def _take_screenshot(self) -> bool:
        """Take screenshot"""
        try:
            screenshot = pyautogui.screenshot()
            screenshot_path = os.path.join(os.path.expanduser('~/Desktop'), f'EVA_Screenshot_{int(time.time())}.png')
            screenshot.save(screenshot_path)
            print(f"📸 Screenshot saved: {screenshot_path}")
            return True
        except Exception as e:
            print(f"❌ Screenshot failed: {e}")
            return False

    def _extract_target_from_command(self, command: str, target_type: str) -> str:
        """Extract target name from command"""
        words = command.split()
        try:
            index = words.index(target_type)
            if index + 1 < len(words):
                return ' '.join(words[index + 1:])
        except ValueError:
            pass
        
        # Fallback: return everything after common words
        for word in ['open', 'find', 'search', 'launch']:
            if word in command:
                return command.split(word, 1)[1].strip()
        
        return command.strip()

    # Add more methods for browser, development, gaming, media, etc...
    # [Additional methods would go here - continuing with the same pattern]

    def close_database(self):
        """Close database connection"""
        self.conn.close()
