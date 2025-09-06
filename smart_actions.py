import pyautogui
import time
import cv2
import numpy as np
import win32gui
import win32api
import win32con
from typing import Optional, Tuple, Dict, Any, List
from local_visual_detector import LocalVisualDetector
from local_action_learner import LocalActionLearner
import threading

class SmartActionSystem:
    def __init__(self):
        """Initialize smart action coordination system"""
        self.visual_detector = LocalVisualDetector()
        self.action_learner = LocalActionLearner()
        self.last_action_success = True
        self.action_timeout = 10  # seconds
        self.retry_attempts = 3
        
        # Configure PyAutoGUI
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.5
        
        print("🎯 Smart Action System initialized")
    
    def smart_click(self, description: str, app: str, 
                   fallback_coords: Optional[Tuple[int, int]] = None,
                   double_click: bool = False) -> bool:
        """Smart clicking with multiple strategies and learning"""
        print(f"🎯 Smart clicking: '{description}' in {app}")
        
        start_time = time.time()
        
        for attempt in range(self.retry_attempts):
            if attempt > 0:
                print(f"🔄 Retry attempt {attempt + 1}/{self.retry_attempts}")
                time.sleep(1)
            
            # Strategy 1: Use learned coordinates
            learned_action = self.action_learner.get_best_action(description, app, 'click')
            
            if learned_action and learned_action['coordinates']:
                print("🧠 Trying learned coordinates...")
                x, y = learned_action['coordinates']
                
                if self._execute_click(x, y, double_click):
                    response_time = time.time() - start_time
                    self.action_learner.record_action(
                        description, app, 'click', (x, y), None, None, True, response_time
                    )
                    return True
                else:
                    print("⚠ Learned coordinates failed")
            
            # Strategy 2: Use template matching
            if learned_action and learned_action['template_name']:
                print("🎨 Trying template matching...")
                screenshot = pyautogui.screenshot()
                x, y, confidence = self.visual_detector.find_template(
                    screenshot, learned_action['template_name']
                )
                
                if x and y and confidence > 0.7:
                    if self._execute_click(x, y, double_click):
                        response_time = time.time() - start_time
                        self.action_learner.record_action(
                            description, app, 'click', (x, y), 
                            learned_action['template_name'], None, True, response_time
                        )
                        return True
            
            # Strategy 3: OCR text detection
            print("🔍 Trying OCR detection...")
            x, y, method = self.visual_detector.find_element_by_multiple_methods(description, app)
            
            if x and y:
                if self._execute_click(x, y, double_click):
                    response_time = time.time() - start_time
                    ocr_text = description if method.startswith('ocr') else None
                    self.action_learner.record_action(
                        description, app, 'click', (x, y), None, ocr_text, True, response_time
                    )
                    return True
            
            # Strategy 4: Use fallback coordinates
            if fallback_coords:
                print("🔄 Trying fallback coordinates...")
                x, y = fallback_coords
                
                if self._execute_click(x, y, double_click):
                    response_time = time.time() - start_time
                    self.action_learner.record_action(
                        description, app, 'click', (x, y), None, None, True, response_time
                    )
                    return True
            
            # Strategy 5: Ask user to teach location (only on final attempt)
            if attempt == self.retry_attempts - 1:
                print("❓ Learning from user...")
                if self._learn_from_user(description, app):
                    # Try one more time with newly learned pattern
                    learned_action = self.action_learner.get_best_action(description, app, 'click')
                    if learned_action and learned_action['coordinates']:
                        x, y = learned_action['coordinates']
                        if self._execute_click(x, y, double_click):
                            response_time = time.time() - start_time
                            self.action_learner.record_action(
                                description, app, 'click', (x, y), None, None, True, response_time
                            )
                            return True
        
        # All strategies failed
        print(f"❌ All strategies failed for: {description}")
        self.action_learner.record_action(description, app, 'click', None, None, None, False, 0)
        return False
    
    def _execute_click(self, x: int, y: int, double_click: bool = False) -> bool:
        """Execute click and verify success"""
        try:
            # Validate coordinates
            screen_width, screen_height = pyautogui.size()
            if not (0 <= x <= screen_width and 0 <= y <= screen_height):
                print(f"❌ Invalid coordinates: ({x}, {y})")
                return False
            
            # Take screenshot before clicking for change detection
            initial_hash = self.visual_detector.get_screen_hash()
            
            # Move mouse and click
            pyautogui.moveTo(x, y, duration=0.2)
            time.sleep(0.1)
            
            if double_click:
                pyautogui.doubleClick(x, y)
                print(f"🖱️ Double-clicked at ({x}, {y})")
            else:
                pyautogui.click(x, y)
                print(f"🖱️ Clicked at ({x}, {y})")
            
            # Wait and check for screen change
            time.sleep(1)
            changed = self.visual_detector.wait_for_screen_change(timeout=3)
            
            if changed:
                print("✅ Click appears successful (screen changed)")
                return True
            else:
                # Secondary verification: check if click had any effect
                # This could be improved with more sophisticated checks
                print("⚠ Click may have failed (no obvious screen change)")
                return False
                
        except Exception as e:
            print(f"❌ Click execution failed: {e}")
            return False
    
    def smart_type_text(self, text: str, app: str, 
                       input_field_description: str = "text input field") -> bool:
        """Smart text typing with input field detection"""
        print(f"⌨️ Smart typing '{text}' in {app}")
        
        try:
            # First, try to find and click input field
            input_found = self.smart_click(input_field_description, app)
            
            if input_found:
                time.sleep(0.5)
                
                # Clear existing text
                pyautogui.hotkey('ctrl', 'a')
                time.sleep(0.1)
                
                # Type new text
                pyautogui.write(text, interval=0.02)
                print(f"✅ Typed '{text}' successfully")
                
                self.action_learner.record_action(f"type {text}", app, 'type', None, None, None, True)
                return True
            else:
                # Fallback: just type (assuming field is already focused)
                pyautogui.write(text, interval=0.02)
                print(f"⚠ Typed '{text}' without field detection")
                
                self.action_learner.record_action(f"type {text}", app, 'type', None, None, None, True)
                return True
                
        except Exception as e:
            print(f"❌ Smart typing failed: {e}")
            self.action_learner.record_action(f"type {text}", app, 'type', None, None, None, False)
            return False
    
    def smart_key_sequence(self, keys: str, description: str, app: str) -> bool:
        """Execute keyboard shortcuts with learning"""
        print(f"⌨️ Executing key sequence: {keys} ({description})")
        
        try:
            # Parse key sequence
            if '+' in keys:
                # Handle combinations like 'ctrl+c'
                key_parts = [k.strip() for k in keys.split('+')]
                pyautogui.hotkey(*key_parts)
            else:
                # Handle single keys
                pyautogui.press(keys)
            
            print(f"✅ Key sequence '{keys}' executed")
            self.action_learner.record_action(description, app, 'keypress', None, None, keys, True)
            return True
            
        except Exception as e:
            print(f"❌ Key sequence failed: {e}")
            self.action_learner.record_action(description, app, 'keypress', None, None, keys, False)
            return False
    
    def smart_drag_and_drop(self, from_desc: str, to_desc: str, app: str) -> bool:
        """Smart drag and drop operation"""
        print(f"🔄 Drag and drop: {from_desc} -> {to_desc}")
        
        try:
            # Find source element
            screenshot = pyautogui.screenshot()
            from_x, from_y, _ = self.visual_detector.find_element_by_multiple_methods(from_desc, app)
            
            if not (from_x and from_y):
                print(f"❌ Could not find source: {from_desc}")
                return False
            
            # Find target element
            to_x, to_y, _ = self.visual_detector.find_element_by_multiple_methods(to_desc, app)
            
            if not (to_x and to_y):
                print(f"❌ Could not find target: {to_desc}")
                return False
            
            # Perform drag and drop
            pyautogui.dragTo(to_x, to_y, duration=1.0, button='left')
            
            print(f"✅ Dragged from ({from_x}, {from_y}) to ({to_x}, {to_y})")
            self.action_learner.record_action(f"drag {from_desc} to {to_desc}", app, 'drag', 
                                            (from_x, from_y, to_x, to_y), None, None, True)
            return True
            
        except Exception as e:
            print(f"❌ Drag and drop failed: {e}")
            self.action_learner.record_action(f"drag {from_desc} to {to_desc}", app, 'drag', 
                                            None, None, None, False)
            return False
    
    def smart_scroll(self, direction: str, amount: int = 3) -> bool:
        """Smart scrolling"""
        try:
            if direction.lower() in ['up', 'top']:
                pyautogui.scroll(amount)
            elif direction.lower() in ['down', 'bottom']:
                pyautogui.scroll(-amount)
            else:
                print(f"❌ Invalid scroll direction: {direction}")
                return False
            
            print(f"✅ Scrolled {direction} by {amount}")
            return True
            
        except Exception as e:
            print(f"❌ Scroll failed: {e}")
            return False
    
    def smart_window_operation(self, operation: str, window_title: str = "") -> bool:
        """Smart window management operations"""
        print(f"🪟 Window operation: {operation}")
        
        try:
            if operation.lower() == 'minimize':
                pyautogui.hotkey('win', 'down')
            elif operation.lower() == 'maximize':
                pyautogui.hotkey('win', 'up')
            elif operation.lower() == 'close':
                pyautogui.hotkey('alt', 'f4')
            elif operation.lower() == 'switch':
                pyautogui.hotkey('alt', 'tab')
            elif operation.lower() == 'restore':
                pyautogui.hotkey('win', 'down')
                time.sleep(0.2)
                pyautogui.hotkey('win', 'up')
            else:
                print(f"❌ Unknown window operation: {operation}")
                return False
            
            print(f"✅ Window {operation} completed")
            return True
            
        except Exception as e:
            print(f"❌ Window operation failed: {e}")
            return False
    
    def _learn_from_user(self, description: str, app: str) -> bool:
        """Interactive learning from user"""
        try:
            print(f"\n🎓 LEARNING MODE: {description} in {app}")
            print("I need to learn where this element is located.")
            print("Options:")
            print("1. Click where the element is (I'll remember coordinates)")
            print("2. Select area for template (more reliable)")
            print("3. Skip learning")
            
            choice = input("Choose option (1/2/3): ").strip()
            
            if choice == '1':
                return self._learn_coordinates(description, app)
            elif choice == '2':
                return self._learn_template(description, app)
            else:
                print("⏩ Learning skipped")
                return False
                
        except Exception as e:
            print(f"❌ Learning failed: {e}")
            return False
    
    def _learn_coordinates(self, description: str, app: str) -> bool:
        """Learn element coordinates from user click"""
        try:
            print("Click on the element within 5 seconds...")
            time.sleep(1)
            
            initial_pos = pyautogui.position()
            start_time = time.time()
            
            while time.time() - start_time < 5:
                current_pos = pyautogui.position()
                if current_pos != initial_pos:
                    # User moved mouse, wait a bit more then record position
                    time.sleep(0.5)
                    x, y = pyautogui.position()
                    
                    # Record the learned coordinates
                    self.action_learner.record_action(description, app, 'click', (x, y), None, None, True)
                    print(f"✅ Learned coordinates ({x}, {y}) for '{description}'")
                    return True
                
                time.sleep(0.1)
            
            print("⏰ Timeout - no movement detected")
            return False
            
        except Exception as e:
            print(f"❌ Coordinate learning failed: {e}")
            return False
    
    def _learn_template(self, description: str, app: str) -> bool:
        """Learn element template from user selection"""
        try:
            template_name = f"{app}_{description.replace(' ', '_')}"
            
            if self.visual_detector.interactive_template_learning(template_name):
                # Record in action learner
                self.action_learner.record_action(description, app, 'click', None, template_name, None, True)
                print(f"✅ Learned template '{template_name}' for '{description}'")
                return True
            else:
                print(f"❌ Template learning failed for '{description}'")
                return False
                
        except Exception as e:
            print(f"❌ Template learning failed: {e}")
            return False
    
    def get_action_stats(self) -> Dict[str, Any]:
        """Get action execution statistics"""
        return self.action_learner.get_learning_stats()
    
    def optimize_system(self):
        """Optimize the action system"""
        print("🔧 Optimizing smart action system...")
        
        # Optimize databases
        self.action_learner.optimize_database()
        
        # Clean up old templates
        self.visual_detector.cleanup_old_templates()
        
        print("✅ System optimization complete")
    
    def export_knowledge(self, filename: str = 'eva_knowledge_export.json'):
        """Export all learned knowledge"""
        return self.action_learner.export_learning_data(filename)
    
    def close(self):
        """Clean shutdown of smart action system"""
        print("🔒 Shutting down Smart Action System...")
        self.action_learner.close()
