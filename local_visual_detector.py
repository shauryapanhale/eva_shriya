import cv2
import numpy as np
import easyocr
import pickle
import os
import hashlib
from PIL import Image, ImageGrab
import pyautogui
from typing import Optional, Tuple, List, Dict, Any
import time

class LocalVisualDetector:
    def __init__(self):
        """100% local visual detection - no cloud needed"""
        self.templates = {}
        self.templates_file = 'eva_templates.pkl'
        
        # Initialize OCR reader
        try:
            self.ocr_reader = easyocr.Reader(['en'], gpu=False)
            print("🔍 OCR engine initialized")
        except Exception as e:
            print(f"⚠ OCR initialization failed: {e}")
            self.ocr_reader = None
        
        # Load existing templates
        self.load_templates()
        print(f"🎨 Loaded {len(self.templates)} visual templates")
    
    def save_templates(self):
        """Save learned templates to disk"""
        try:
            with open(self.templates_file, 'wb') as f:
                pickle.dump(self.templates, f)
            print(f"💾 Saved {len(self.templates)} templates")
        except Exception as e:
            print(f"❌ Failed to save templates: {e}")
    
    def load_templates(self):
        """Load previously learned templates"""
        try:
            if os.path.exists(self.templates_file):
                with open(self.templates_file, 'rb') as f:
                    self.templates = pickle.load(f)
        except Exception as e:
            print(f"⚠ Failed to load templates: {e}")
            self.templates = {}
    
    def find_text_ocr(self, screenshot, target_text: str, confidence: float = 0.5) -> Tuple[Optional[int], Optional[int], float]:
        """Find text in screenshot using OCR"""
        if not self.ocr_reader:
            return None, None, 0.0
        
        try:
            # Convert PIL to numpy if needed
            if hasattr(screenshot, 'save'):
                screenshot_np = np.array(screenshot)
            else:
                screenshot_np = screenshot
            
            # Use EasyOCR to find text
            results = self.ocr_reader.readtext(screenshot_np)
            
            best_match = None
            best_confidence = 0.0
            best_center = (None, None)
            
            for (bbox, text, conf) in results:
                # Check if target text is in detected text (case insensitive)
                if conf > confidence and target_text.lower() in text.lower():
                    if conf > best_confidence:
                        best_confidence = conf
                        best_match = text
                        
                        # Calculate center of bounding box
                        points = np.array(bbox)
                        center_x = int(np.mean(points[:, 0]))
                        center_y = int(np.mean(points[:, 1]))
                        best_center = (center_x, center_y)
            
            if best_match:
                print(f"🔍 OCR found '{target_text}' as '{best_match}' at {best_center} (confidence: {best_confidence:.2f})")
                return best_center[0], best_center[1], best_confidence
            
            print(f"❌ OCR: '{target_text}' not found with sufficient confidence")
            return None, None, 0.0
            
        except Exception as e:
            print(f"❌ OCR error: {e}")
            return None, None, 0.0
    
    def find_template(self, screenshot, template_name: str, threshold: float = 0.7) -> Tuple[Optional[int], Optional[int], float]:
        """Find UI element using template matching"""
        if template_name not in self.templates:
            return None, None, 0.0
        
        try:
            # Convert PIL to numpy if needed
            if hasattr(screenshot, 'save'):
                screenshot_np = np.array(screenshot)
            else:
                screenshot_np = screenshot
            
            template = self.templates[template_name]
            
            # Convert to grayscale for template matching
            if len(screenshot_np.shape) == 3:
                screenshot_gray = cv2.cvtColor(screenshot_np, cv2.COLOR_RGB2GRAY)
            else:
                screenshot_gray = screenshot_np
                
            if len(template.shape) == 3:
                template_gray = cv2.cvtColor(template, cv2.COLOR_RGB2GRAY)
            else:
                template_gray = template
            
            # Template matching with multiple scales
            best_val = 0
            best_loc = None
            best_scale = 1.0
            
            scales = [0.8, 0.9, 1.0, 1.1, 1.2]  # Try different scales
            
            for scale in scales:
                if scale != 1.0:
                    # Resize template
                    new_width = int(template_gray.shape[1] * scale)
                    new_height = int(template_gray.shape[0] * scale)
                    scaled_template = cv2.resize(template_gray, (new_width, new_height))
                else:
                    scaled_template = template_gray
                
                # Skip if template is larger than screenshot
                if (scaled_template.shape[0] > screenshot_gray.shape[0] or 
                    scaled_template.shape[1] > screenshot_gray.shape[1]):
                    continue
                
                # Template matching
                result = cv2.matchTemplate(screenshot_gray, scaled_template, cv2.TM_CCOEFF_NORMED)
                _, max_val, _, max_loc = cv2.minMaxLoc(result)
                
                if max_val > best_val:
                    best_val = max_val
                    best_loc = max_loc
                    best_scale = scale
            
            if best_val > threshold and best_loc:
                # Calculate center coordinates
                template_h, template_w = template_gray.shape
                center_x = best_loc[0] + int((template_w * best_scale) // 2)
                center_y = best_loc[1] + int((template_h * best_scale) // 2)
                
                print(f"🎨 Template '{template_name}' found at ({center_x}, {center_y}) with confidence {best_val:.2f}")
                return center_x, center_y, best_val
            else:
                print(f"❌ Template '{template_name}' not found (best confidence: {best_val:.2f})")
                return None, None, best_val
                
        except Exception as e:
            print(f"❌ Template matching error: {e}")
            return None, None, 0.0
    
    def learn_template(self, name: str, x: int, y: int, w: int, h: int) -> bool:
        """Learn new UI element template from screen coordinates"""
        try:
            # Take screenshot
            screenshot = pyautogui.screenshot()
            screenshot_np = np.array(screenshot)
            
            # Extract template region with validation
            if (x >= 0 and y >= 0 and 
                x + w <= screenshot_np.shape[1] and 
                y + h <= screenshot_np.shape[0] and
                w > 0 and h > 0):
                
                template = screenshot_np[y:y+h, x:x+w]
                
                if template.size > 0:
                    self.templates[name] = template
                    self.save_templates()
                    print(f"✅ Learned template '{name}' from region ({x},{y},{w},{h})")
                    return True
                else:
                    print(f"❌ Invalid template region for '{name}'")
                    return False
            else:
                print(f"❌ Invalid coordinates for template '{name}'")
                return False
                
        except Exception as e:
            print(f"❌ Failed to learn template '{name}': {e}")
            return False
    
    def interactive_template_learning(self, name: str) -> bool:
        """Interactive template learning - user selects area"""
        try:
            print(f"\n🎯 Learning template for '{name}'...")
            print("Instructions:")
            print("1. Position cursor at TOP-LEFT corner of the element")
            print("2. Press ENTER")
            
            input("Press ENTER when ready...")
            x1, y1 = pyautogui.position()
            print(f"   Top-left: ({x1}, {y1})")
            
            print("3. Position cursor at BOTTOM-RIGHT corner of the element")
            print("4. Press ENTER")
            
            input("Press ENTER when ready...")
            x2, y2 = pyautogui.position()
            print(f"   Bottom-right: ({x2}, {y2})")
            
            # Calculate width and height
            w = x2 - x1
            h = y2 - y1
            
            if w > 0 and h > 0:
                return self.learn_template(name, x1, y1, w, h)
            else:
                print("❌ Invalid selection area")
                return False
                
        except Exception as e:
            print(f"❌ Interactive learning failed: {e}")
            return False
    
    def find_color_region(self, screenshot, target_color: Tuple[int, int, int], tolerance: int = 30) -> List[Tuple[int, int]]:
        """Find regions of specific color"""
        try:
            if hasattr(screenshot, 'save'):
                screenshot_np = np.array(screenshot)
            else:
                screenshot_np = screenshot
            
            # Create mask for target color
            lower = np.array([max(0, c - tolerance) for c in target_color])
            upper = np.array([min(255, c + tolerance) for c in target_color])
            
            mask = cv2.inRange(screenshot_np, lower, upper)
            
            # Find contours
            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            centers = []
            for contour in contours:
                if cv2.contourArea(contour) > 100:  # Filter small regions
                    M = cv2.moments(contour)
                    if M["m00"] != 0:
                        center_x = int(M["m10"] / M["m00"])
                        center_y = int(M["m01"] / M["m00"])
                        centers.append((center_x, center_y))
            
            return centers
            
        except Exception as e:
            print(f"❌ Color detection error: {e}")
            return []
    
    def find_element_by_multiple_methods(self, target_description: str, app_context: str = "") -> Tuple[Optional[int], Optional[int], str]:
        """Find element using multiple detection methods"""
        screenshot = pyautogui.screenshot()
        
        methods_tried = []
        
        # Method 1: OCR text detection
        x, y, confidence = self.find_text_ocr(screenshot, target_description)
        methods_tried.append(f"OCR: {confidence:.2f}")
        
        if x and y and confidence > 0.6:
            print(f"✅ Found '{target_description}' using OCR")
            return x, y, "ocr"
        
        # Method 2: Template matching
        template_name = f"{app_context}_{target_description.replace(' ', '_')}"
        if template_name in self.templates:
            x, y, confidence = self.find_template(screenshot, template_name)
            methods_tried.append(f"Template: {confidence:.2f}")
            
            if x and y and confidence > 0.7:
                print(f"✅ Found '{target_description}' using template matching")
                return x, y, "template"
        
        # Method 3: Fuzzy OCR (try partial matches)
        if self.ocr_reader:
            try:
                results = self.ocr_reader.readtext(np.array(screenshot))
                for (bbox, text, conf) in results:
                    # Try fuzzy matching
                    similarity = self._calculate_text_similarity(target_description.lower(), text.lower())
                    if similarity > 0.7 and conf > 0.5:
                        points = np.array(bbox)
                        center_x = int(np.mean(points[:, 0]))
                        center_y = int(np.mean(points[:, 1]))
                        print(f"✅ Found '{target_description}' using fuzzy OCR (similarity: {similarity:.2f})")
                        return center_x, center_y, "fuzzy_ocr"
            except Exception as e:
                methods_tried.append(f"Fuzzy OCR: Error")
        
        print(f"❌ Could not find '{target_description}' using any method: {', '.join(methods_tried)}")
        return None, None, "none"
    
    def _calculate_text_similarity(self, text1: str, text2: str) -> float:
        """Calculate text similarity using simple character-based method"""
        try:
            # Simple character overlap similarity
            set1 = set(text1.lower())
            set2 = set(text2.lower())
            
            intersection = len(set1.intersection(set2))
            union = len(set1.union(set2))
            
            if union == 0:
                return 0.0
            
            return intersection / union
            
        except Exception:
            return 0.0
    
    def capture_region(self, x: int, y: int, w: int, h: int) -> Optional[np.ndarray]:
        """Capture specific screen region"""
        try:
            screenshot = pyautogui.screenshot(region=(x, y, w, h))
            return np.array(screenshot)
        except Exception as e:
            print(f"❌ Region capture failed: {e}")
            return None
    
    def get_screen_hash(self) -> str:
        """Get hash of current screen for change detection"""
        try:
            screenshot = pyautogui.screenshot()
            screenshot_bytes = screenshot.tobytes()
            return hashlib.md5(screenshot_bytes).hexdigest()
        except Exception as e:
            print(f"❌ Screen hash failed: {e}")
            return ""
    
    def wait_for_screen_change(self, timeout: int = 5) -> bool:
        """Wait for screen to change (useful after clicking)"""
        try:
            initial_hash = self.get_screen_hash()
            start_time = time.time()
            
            while time.time() - start_time < timeout:
                time.sleep(0.5)
                current_hash = self.get_screen_hash()
                
                if current_hash != initial_hash:
                    print("✅ Screen changed detected")
                    return True
            
            print("⚠ No screen change detected within timeout")
            return False
            
        except Exception as e:
            print(f"❌ Screen change detection failed: {e}")
            return False
    
    def cleanup_old_templates(self, max_age_days: int = 30):
        """Remove old unused templates"""
        # This would require storing timestamp info with templates
        # For now, just remove templates that are too large
        try:
            removed = 0
            for name, template in list(self.templates.items()):
                if template.size > 1000000:  # Remove very large templates (>1MB)
                    del self.templates[name]
                    removed += 1
            
            if removed > 0:
                self.save_templates()
                print(f"🧹 Removed {removed} large templates")
                
        except Exception as e:
            print(f"❌ Template cleanup failed: {e}")
