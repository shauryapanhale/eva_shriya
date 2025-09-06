import subprocess
import time
import os
import json
import shutil
from typing import Dict, List, Optional, Tuple
import pyautogui
import urllib.parse
import win32gui
import win32api
import win32con

class BrowserAutomation:
    def __init__(self):
        """Initialize browser automation system"""
        self.chrome_profiles = self.scan_chrome_profiles()
        self.firefox_profiles = self.scan_firefox_profiles()
        self.edge_profiles = self.scan_edge_profiles()
        
        self.browser_commands = {
            'chrome': 'chrome',
            'firefox': 'firefox',
            'edge': 'msedge'
        }
        
        print(f"🌐 Browser Automation initialized")
        print(f"   📱 Chrome profiles: {len(self.chrome_profiles)}")
        print(f"   🦊 Firefox profiles: {len(self.firefox_profiles)}")
        print(f"   🔷 Edge profiles: {len(self.edge_profiles)}")
    
    def scan_chrome_profiles(self) -> Dict[str, Dict[str, str]]:
        """Scan for Chrome profiles and their associated accounts"""
        profiles = {}
        chrome_data_path = os.path.expanduser(r"~\AppData\Local\Google\Chrome\User Data")
        
        if not os.path.exists(chrome_data_path):
            return profiles
        
        try:
            for item in os.listdir(chrome_data_path):
                if item.startswith('Profile') or item == 'Default':
                    profile_path = os.path.join(chrome_data_path, item)
                    prefs_file = os.path.join(profile_path, 'Preferences')
                    
                    if os.path.exists(prefs_file):
                        try:
                            with open(prefs_file, 'r', encoding='utf-8') as f:
                                prefs = json.load(f)
                                
                                # Get account info
                                account_info = prefs.get('account_info', [])
                                profile_name = item
                                email = 'Unknown'
                                
                                if account_info:
                                    email = account_info[0].get('email', 'Unknown')
                                    profile_name = account_info[0].get('given_name', item)
                                
                                # Get profile display name
                                profile_info = prefs.get('profile', {})
                                display_name = profile_info.get('name', profile_name)
                                
                                profiles[email.lower()] = {
                                    'directory': item,
                                    'display_name': display_name,
                                    'email': email,
                                    'path': profile_path
                                }
                                
                                # Also add by display name for easy access
                                profiles[display_name.lower()] = profiles[email.lower()]
                                
                        except Exception as e:
                            # Fallback for corrupted preferences
                            profiles[item.lower()] = {
                                'directory': item,
                                'display_name': item,
                                'email': 'Unknown',
                                'path': profile_path
                            }
        except Exception as e:
            print(f"⚠ Chrome profile scan error: {e}")
        
        return profiles
    
    def scan_firefox_profiles(self) -> Dict[str, Dict[str, str]]:
        """Scan for Firefox profiles"""
        profiles = {}
        firefox_data_path = os.path.expanduser(r"~\AppData\Roaming\Mozilla\Firefox\Profiles")
        
        if not os.path.exists(firefox_data_path):
            return profiles
        
        try:
            for item in os.listdir(firefox_data_path):
                profile_path = os.path.join(firefox_data_path, item)
                if os.path.isdir(profile_path):
                    profiles[item.lower()] = {
                        'directory': item,
                        'display_name': item,
                        'path': profile_path
                    }
        except Exception as e:
            print(f"⚠ Firefox profile scan error: {e}")
        
        return profiles
    
    def scan_edge_profiles(self) -> Dict[str, Dict[str, str]]:
        """Scan for Edge profiles"""
        profiles = {}
        edge_data_path = os.path.expanduser(r"~\AppData\Local\Microsoft\Edge\User Data")
        
        if not os.path.exists(edge_data_path):
            return profiles
        
        try:
            for item in os.listdir(edge_data_path):
                if item.startswith('Profile') or item == 'Default':
                    profile_path = os.path.join(edge_data_path, item)
                    if os.path.isdir(profile_path):
                        profiles[item.lower()] = {
                            'directory': item,
                            'display_name': item,
                            'path': profile_path
                        }
        except Exception as e:
            print(f"⚠ Edge profile scan error: {e}")
        
        return profiles
    
    def open_browser_with_profile(self, browser: str = 'chrome', profile: str = 'default', 
                                 url: str = '', new_window: bool = True) -> bool:
        """Open browser with specific profile"""
        try:
            browser = browser.lower()
            profile = profile.lower()
            
            if browser == 'chrome':
                return self._open_chrome_with_profile(profile, url, new_window)
            elif browser == 'firefox':
                return self._open_firefox_with_profile(profile, url)
            elif browser == 'edge':
                return self._open_edge_with_profile(profile, url, new_window)
            else:
                print(f"❌ Unsupported browser: {browser}")
                return False
                
        except Exception as e:
            print(f"❌ Browser opening failed: {e}")
            return False
    
    def _open_chrome_with_profile(self, profile: str, url: str, new_window: bool) -> bool:
        """Open Chrome with specific profile"""
        try:
            # Find profile directory
            profile_info = self.chrome_profiles.get(profile)
            if not profile_info:
                # Try default profile
                profile_info = self.chrome_profiles.get('default', {'directory': 'Default'})
            
            profile_dir = profile_info['directory']
            
            # Build Chrome command
            cmd = [
                'start', 'chrome',
                f'--profile-directory={profile_dir}',
                '--no-first-run',
                '--no-default-browser-check'
            ]
            
            if new_window:
                cmd.append('--new-window')
            
            if url:
                cmd.append(url)
            
            # Execute command
            subprocess.run(' '.join(cmd), shell=True)
            
            print(f"✅ Opened Chrome with profile: {profile_info.get('display_name', profile)}")
            if url:
                print(f"   🔗 URL: {url}")
            
            time.sleep(2)  # Wait for browser to load
            return True
            
        except Exception as e:
            print(f"❌ Chrome opening failed: {e}")
            return False
    
    def _open_firefox_with_profile(self, profile: str, url: str) -> bool:
        """Open Firefox with specific profile"""
        try:
            profile_info = self.firefox_profiles.get(profile)
            if not profile_info:
                # Use default profile
                cmd = ['start', 'firefox']
            else:
                profile_dir = profile_info['directory']
                cmd = ['start', 'firefox', '-P', profile_dir]
            
            if url:
                cmd.append(url)
            
            subprocess.run(' '.join(cmd), shell=True)
            print(f"✅ Opened Firefox with profile: {profile}")
            
            time.sleep(3)  # Firefox takes longer to load
            return True
            
        except Exception as e:
            print(f"❌ Firefox opening failed: {e}")
            return False
    
    def _open_edge_with_profile(self, profile: str, url: str, new_window: bool) -> bool:
        """Open Edge with specific profile"""
        try:
            profile_info = self.edge_profiles.get(profile)
            if not profile_info:
                profile_dir = 'Default'
            else:
                profile_dir = profile_info['directory']
            
            cmd = [
                'start', 'msedge',
                f'--profile-directory={profile_dir}'
            ]
            
            if new_window:
                cmd.append('--new-window')
            
            if url:
                cmd.append(url)
            
            subprocess.run(' '.join(cmd), shell=True)
            print(f"✅ Opened Edge with profile: {profile}")
            
            time.sleep(2)
            return True
            
        except Exception as e:
            print(f"❌ Edge opening failed: {e}")
            return False
    
    def search_web(self, query: str, search_engine: str = 'google', 
                   browser: str = 'chrome', profile: str = 'default') -> bool:
        """Search the web using specified search engine"""
        try:
            # Encode query for URL
            encoded_query = urllib.parse.quote_plus(query)
            
            # Build search URL
            search_urls = {
                'google': f'https://www.google.com/search?q={encoded_query}',
                'bing': f'https://www.bing.com/search?q={encoded_query}',
                'duckduckgo': f'https://duckduckgo.com/?q={encoded_query}',
                'yahoo': f'https://search.yahoo.com/search?p={encoded_query}'
            }
            
            search_url = search_urls.get(search_engine.lower(), search_urls['google'])
            
            # Open browser with search
            success = self.open_browser_with_profile(browser, profile, search_url)
            
            if success:
                print(f"🔍 Searched for '{query}' on {search_engine}")
            
            return success
            
        except Exception as e:
            print(f"❌ Web search failed: {e}")
            return False
    
    def open_youtube(self, search_query: str = '', profile: str = 'default', 
                    browser: str = 'chrome') -> bool:
        """Open YouTube with optional search"""
        try:
            if search_query:
                encoded_query = urllib.parse.quote_plus(search_query)
                youtube_url = f'https://www.youtube.com/results?search_query={encoded_query}'
                print(f"📺 Opening YouTube search for: {search_query}")
            else:
                youtube_url = 'https://www.youtube.com'
                print("📺 Opening YouTube")
            
            return self.open_browser_with_profile(browser, profile, youtube_url)
            
        except Exception as e:
            print(f"❌ YouTube opening failed: {e}")
            return False
    
    def open_social_media(self, platform: str, profile: str = 'default', 
                         browser: str = 'chrome') -> bool:
        """Open social media platforms"""
        try:
            social_urls = {
                'facebook': 'https://www.facebook.com',
                'twitter': 'https://twitter.com',
                'instagram': 'https://www.instagram.com',
                'linkedin': 'https://www.linkedin.com',
                'reddit': 'https://www.reddit.com',
                'discord': 'https://discord.com/app',
                'whatsapp': 'https://web.whatsapp.com',
                'telegram': 'https://web.telegram.org'
            }
            
            platform = platform.lower()
            if platform not in social_urls:
                print(f"❌ Unsupported social media platform: {platform}")
                return False
            
            url = social_urls[platform]
            success = self.open_browser_with_profile(browser, profile, url)
            
            if success:
                print(f"📱 Opened {platform.title()}")
            
            return success
            
        except Exception as e:
            print(f"❌ Social media opening failed: {e}")
            return False
    
    def open_email(self, email_service: str = 'gmail', profile: str = 'default', 
                   browser: str = 'chrome') -> bool:
        """Open email services"""
        try:
            email_urls = {
                'gmail': 'https://mail.google.com',
                'outlook': 'https://outlook.live.com',
                'yahoo': 'https://mail.yahoo.com',
                'protonmail': 'https://mail.protonmail.com'
            }
            
            email_service = email_service.lower()
            if email_service not in email_urls:
                print(f"❌ Unsupported email service: {email_service}")
                return False
            
            url = email_urls[email_service]
            success = self.open_browser_with_profile(browser, profile, url)
            
            if success:
                print(f"📧 Opened {email_service.title()}")
            
            return success
            
        except Exception as e:
            print(f"❌ Email opening failed: {e}")
            return False
    
    def open_development_tools(self, tool: str, profile: str = 'default', 
                              browser: str = 'chrome') -> bool:
        """Open development tools and platforms"""
        try:
            dev_urls = {
                'github': 'https://github.com',
                'stackoverflow': 'https://stackoverflow.com',
                'codepen': 'https://codepen.io',
                'jsfiddle': 'https://jsfiddle.net',
                'replit': 'https://replit.com',
                'codesandbox': 'https://codesandbox.io',
                'glitch': 'https://glitch.com',
                'netlify': 'https://app.netlify.com',
                'vercel': 'https://vercel.com/dashboard'
            }
            
            tool = tool.lower()
            if tool not in dev_urls:
                print(f"❌ Unsupported development tool: {tool}")
                return False
            
            url = dev_urls[tool]
            success = self.open_browser_with_profile(browser, profile, url)
            
            if success:
                print(f"💻 Opened {tool.title()}")
            
            return success
            
        except Exception as e:
            print(f"❌ Development tool opening failed: {e}")
            return False
    
    def browser_navigation(self, action: str, browser_window_title: str = None) -> bool:
        """Control browser navigation (back, forward, refresh, etc.)"""
        try:
            # Find browser window if title specified
            if browser_window_title:
                hwnd = win32gui.FindWindow(None, browser_window_title)
                if hwnd:
                    win32gui.SetForegroundWindow(hwnd)
                    time.sleep(0.5)
            
            # Execute navigation action
            if action.lower() == 'back':
                pyautogui.hotkey('alt', 'left')
                print("⬅️ Navigated back")
            elif action.lower() == 'forward':
                pyautogui.hotkey('alt', 'right')
                print("➡️ Navigated forward")
            elif action.lower() == 'refresh':
                pyautogui.hotkey('f5')
                print("🔄 Refreshed page")
            elif action.lower() == 'newtab':
                pyautogui.hotkey('ctrl', 't')
                print("📂 Opened new tab")
            elif action.lower() == 'closetab':
                pyautogui.hotkey('ctrl', 'w')
                print("❌ Closed tab")
            elif action.lower() == 'home':
                pyautogui.hotkey('alt', 'home')
                print("🏠 Navigated to home page")
            else:
                print(f"❌ Unknown navigation action: {action}")
                return False
            
            return True
            
        except Exception as e:
            print(f"❌ Browser navigation failed: {e}")
            return False
    
    def download_file(self, url: str, download_path: str = None, 
                     profile: str = 'default', browser: str = 'chrome') -> bool:
        """Download file from URL"""
        try:
            if download_path is None:
                download_path = os.path.expanduser("~/Downloads")
            
            # Open URL in browser
            success = self.open_browser_with_profile(browser, profile, url)
            
            if success:
                # Wait for page to load
                time.sleep(3)
                
                # Try to trigger download (Ctrl+S)
                pyautogui.hotkey('ctrl', 's')
                time.sleep(1)
                
                # If download dialog appears, you might need to handle it
                # This is a basic implementation
                print(f"💾 Initiated download from: {url}")
                return True
            
            return False
            
        except Exception as e:
            print(f"❌ Download failed: {e}")
            return False
    
    def close_browser(self, browser: str = 'chrome') -> bool:
        """Close browser completely"""
        try:
            if browser.lower() == 'chrome':
                subprocess.run(['taskkill', '/f', '/im', 'chrome.exe'], 
                             capture_output=True)
            elif browser.lower() == 'firefox':
                subprocess.run(['taskkill', '/f', '/im', 'firefox.exe'], 
                             capture_output=True)
            elif browser.lower() == 'edge':
                subprocess.run(['taskkill', '/f', '/im', 'msedge.exe'], 
                             capture_output=True)
            
            print(f"✅ Closed {browser}")
            return True
            
        except Exception as e:
            print(f"❌ Browser closing failed: {e}")
            return False
    
    def get_profile_info(self, browser: str = 'chrome') -> Dict[str, any]:
        """Get information about browser profiles"""
        try:
            if browser.lower() == 'chrome':
                return {
                    'browser': 'Chrome',
                    'profiles': self.chrome_profiles,
                    'count': len(self.chrome_profiles)
                }
            elif browser.lower() == 'firefox':
                return {
                    'browser': 'Firefox',
                    'profiles': self.firefox_profiles,
                    'count': len(self.firefox_profiles)
                }
            elif browser.lower() == 'edge':
                return {
                    'browser': 'Edge',
                    'profiles': self.edge_profiles,
                    'count': len(self.edge_profiles)
                }
            else:
                return {'error': f'Unsupported browser: {browser}'}
                
        except Exception as e:
            return {'error': str(e)}
