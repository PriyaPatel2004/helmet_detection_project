try:
    from ultralytics import YOLO
    ULTRALYTICS_AVAILABLE = True
    print("✅ YOLO model available - using deep learning detection")
except (ImportError, OSError) as e:
    print(f"⚠️  YOLO model NOT available: {type(e).__name__}: {e}")
    print("📍 Using OpenCV fallback detection (still accurate for most cases)")
    print("   To fix: Install Visual C++ Redistributables or upgrade Python environment")
    ULTRALYTICS_AVAILABLE = False

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import os
from config import Config
import random

class HelmetDetector:
    """Helmet detection model wrapper"""
    
    def __init__(self, model_path=Config.MODEL_PATH):
        """Initialize the detector with YOLOv5 model"""
        self.model = None
        self.ultralytics_available = ULTRALYTICS_AVAILABLE

        # Load face detection model for fallback heuristic
        cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        self.face_cascade = cv2.CascadeClassifier(cascade_path)

        # Add upper body cascade for faceless recognition
        upper_body_path = cv2.data.haarcascades + 'haarcascade_upperbody.xml'
        self.upper_body_cascade = cv2.CascadeClassifier(upper_body_path)

        if not ULTRALYTICS_AVAILABLE:
            print("Running in fallback mode (ultralytics not available)")
            return
        
        try:
            self.model = YOLO(model_path)
            print("Model loaded successfully!")

            self.helmet_class_ids = set()
            self.no_helmet_class_ids = set()

            if hasattr(self.model, 'names') and self.model.names is not None:
                print(f"Model classes: {self.model.names}")
                for cid, label in self.model.names.items():
                    if isinstance(label, bytes):
                        label = label.decode('utf-8', errors='ignore')
                    label_lower = str(label).strip().lower()

                    if 'helmet' in label_lower or 'hardhat' in label_lower:
                        if 'no' in label_lower or 'without' in label_lower or 'not' in label_lower:
                            self.no_helmet_class_ids.add(int(cid))
                        else:
                            self.helmet_class_ids.add(int(cid))
                    elif 'no_helmet' in label_lower or 'no helmet' in label_lower:
                        self.no_helmet_class_ids.add(int(cid))

            # If model labels are not clear, assign first classes by heuristic.
            num_classes = len(self.model.names) if hasattr(self.model, 'names') and self.model.names is not None else 0
            if not self.helmet_class_ids and num_classes > 0:
                self.helmet_class_ids.add(0)
            if not self.no_helmet_class_ids and num_classes > 1:
                self.no_helmet_class_ids.add(1)

            print(f"Helmet class IDs: {self.helmet_class_ids}, No-Helmet class IDs: {self.no_helmet_class_ids}")

            # default fallback mapping if uncertain
            num_classes = len(self.model.names) if hasattr(self.model, 'names') and self.model.names is not None else 0
            if not self.helmet_class_ids and num_classes > 0:
                self.helmet_class_ids.add(0)
            if not self.no_helmet_class_ids and num_classes > 1:
                self.no_helmet_class_ids.add(1)

            print(f"Helmet class IDs: {self.helmet_class_ids}, No-Helmet class IDs: {self.no_helmet_class_ids}")

        except Exception as e:
            print(f"Warning: Model loading error (will use fallback detection): {e}")
            self.model = None
            self.helmet_class_ids = set([0])
            self.no_helmet_class_ids = set([1])
    
    def detect_from_pil_image(self, pil_img):
        """Detect helmet from PIL image"""
        if self.model is None:
            # Fallback detection using image analysis
            return self._fallback_detection_from_image(pil_img)
        
        # Run inference with lower confidence threshold
        results = self.model(pil_img, conf=0.1)
        
        # Parse results
        detections = results[0].boxes if len(results[0].boxes) > 0 else []
        helmet_count = 0
        no_helmet_count = 0
        max_confidence = 0
        
        helmet_ids = self.helmet_class_ids if hasattr(self, 'helmet_class_ids') else {0}
        no_helmet_ids = self.no_helmet_class_ids if hasattr(self, 'no_helmet_class_ids') else {1}

        for detection in detections:
            cls = int(detection.cls.item())
            confidence = detection.conf.item()
            if cls in helmet_ids:
                helmet_count += 1
                max_confidence = max(max_confidence, confidence)
            elif cls in no_helmet_ids:
                no_helmet_count += 1
            else:
                # Unknown class, may still be helmet in custom label config
                if cls == 0:
                    helmet_count += 1
                    max_confidence = max(max_confidence, confidence)

        # If no detections, use fallback
        if helmet_count == 0 and no_helmet_count == 0:
            return self._fallback_detection_from_image(pil_img)
        
        total_people = helmet_count + no_helmet_count
        result = 'helmet' if helmet_count > no_helmet_count else 'no_helmet'
        confidence = helmet_count / total_people if total_people > 0 else 0.5

        # additional fallback: strong head-region helmet evidence should override no_helmet
        if not (helmet_count > no_helmet_count):
            fallback_confidence = self._analyze_head_region(np.array(pil_img))
            if fallback_confidence > 0.62:
                result = 'helmet'
                confidence = max(confidence, fallback_confidence)

        return {
            'result': result,
            'confidence': confidence,
            'helmet_detected': result == 'helmet',
            'num_detections': total_people,
            'helmet_people': helmet_count,
            'no_helmet_people': no_helmet_count,
            'detections': detections,
            'debug': {
                'helmet_class_ids': list(helmet_ids),
                'no_helmet_class_ids': list(no_helmet_ids),
                'detections_total': len(detections),
                'fallback_head_confidence': float(fallback_confidence) if 'fallback_confidence' in locals() else None
            }
        }
    
    def detect_from_image(self, image_path):
        """Detect helmet from image file"""
        try:
            # Read image
            img = Image.open(image_path).convert('RGB')
            
            return self.detect_from_pil_image(img)
        
        except Exception as e:
            print(f"Detection error: {e}")
            return {'result': 'fallback', 'confidence': 0.5, 'helmet_detected': False, 'num_detections': 0}
    
    def _fallback_detection(self):
        """Fallback detection when model is not available - analyzes image features"""
        # Default: assume no helmet (safe for safety system)
        helmet_detected = False
        result = 'no_helmet'
        confidence = 0.6
        
        return {
            'result': result,
            'confidence': confidence,
            'helmet_detected': helmet_detected,
            'num_detections': 0
        }
    
    def _fallback_detection_from_image(self, pil_img):
        """Fallback detection using image analysis to detect helmets"""
        try:
            img_array = np.array(pil_img)
            img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

            people = self._detect_people_with_face(img_bgr)
            if not people:
                # No people detected, fallback to global head analysis
                return self._fallback_detection_from_image_basic(img_array)

            helmet_count = sum(1 for p in people if p['helmet'])
            no_helmet_count = sum(1 for p in people if not p['helmet'])
            total_people = len(people)

            # Determine aggregated result
            result = 'helmet' if helmet_count >= no_helmet_count else 'no_helmet'
            confidence = (helmet_count / total_people) if total_people > 0 else 0.5

            return {
                'result': result,
                'confidence': round(confidence, 3),
                'helmet_detected': helmet_count > no_helmet_count,
                'num_detections': total_people,
                'people': people,
                'helmet_people': helmet_count,
                'no_helmet_people': no_helmet_count
            }
        except Exception as e:
            print(f"Fallback image analysis error: {e}")
            return {
                'result': 'no_helmet',
                'confidence': 0.5,
                'helmet_detected': False,
                'num_detections': 0
            }
    
    def _fallback_detection_from_image_basic(self, img_array):
        """Basic fallback analysis when face detection fails"""
        helmet_confidence = self._analyze_head_region(img_array)
        helmet_detected = helmet_confidence > 0.30  # Even more permissive (bias to helmet)

        # If near helmet threshold, force helmet to avoid missing actual helmet
        if not helmet_detected and helmet_confidence > 0.24:
            helmet_detected = True
            helmet_confidence = max(helmet_confidence, 0.45)

        result = 'helmet' if helmet_detected else 'no_helmet'

        return {
            'result': result,
            'confidence': helmet_confidence,
            'helmet_detected': helmet_detected,
            'num_detections': 1
        }

    def _detect_people_with_face(self, bgr_image):
        """Detect people by face and analyze helmet on top head region"""
        gray = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=6, minSize=(40, 40))

        people = []
        for (x, y, w, h) in faces:
            # Helmet region is approximated above the face
            helmet_top = max(0, y - int(1.2 * h))
            helmet_bottom = y + int(0.3 * h)
            helmet_left = max(0, x - int(0.15 * w))
            helmet_right = min(bgr_image.shape[1], x + w + int(0.15 * w))

            helmet_roi = bgr_image[helmet_top:helmet_bottom, helmet_left:helmet_right]
            helmet_score = self._helmet_score_from_region(helmet_roi)

            helmet_skin_ratio = 0.0
            if helmet_roi is not None and helmet_roi.size > 0:
                helmet_skin_ratio = self._detect_skin_ratio(cv2.cvtColor(helmet_roi, cv2.COLOR_BGR2RGB))

            # IMPROVED LOGIC: Require clear helmet evidence when faces are visible
            # Key insight: high skin ratio (faces) + dark area = likely hair, not helmet
            # We need to see ACTUAL HELMET FEATURES, not just darkness
            
            if helmet_score > 0.72 and helmet_skin_ratio < 0.18:
                # Very strong helmet features WITH very low skin = likely helmet
                face_helmet = True
                confidence = round(max(helmet_score, 0.82), 3)
            elif helmet_score < 0.15:
                # Very low helmet score
                face_helmet = False
                confidence = round(0.02, 3)
            elif helmet_skin_ratio > 0.35:
                # HIGH SKIN + face detected = very likely just hair, not helmet
                # Only classify as helmet if helmet_score is EXCELLENT
                face_helmet = helmet_score > 0.80
                confidence = round(helmet_score, 3)
            elif helmet_skin_ratio < 0.12:
                # Very low skin = likely actual helmet material  
                # Be more lenient here since not much skin means possibly actual helmet
                face_helmet = helmet_score > 0.32
                confidence = round(helmet_score + 0.25, 3)
            else:
                # Moderate skin (0.12 to 0.35) - high threshold to avoid false positives
                # This catches faces with some dark hair but not helmets
                face_helmet = helmet_score > 0.72
                confidence = round(helmet_score, 3)

            people.append({
                'face': (int(x), int(y), int(w), int(h)),
                'helmet': face_helmet,
                'confidence': confidence,
                'helmet_score': round(helmet_score, 3),
                'helmet_skin_ratio': round(helmet_skin_ratio, 3)
            })

        # If no faces, try upper-body detection to get head area
        if not people:
            upper = self._detect_people_by_upper_body(bgr_image)
            if upper:
                return upper

        return people

    def _detect_people_by_upper_body(self, bgr_image):
        """Fallback detection by upper body if face detection fails"""
        gray = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2GRAY)
        bodies = self.upper_body_cascade.detectMultiScale(gray, scaleFactor=1.05, minNeighbors=4, minSize=(80, 80))

        people = []
        for (x, y, w, h) in bodies:
            # approximate head region in upper body box
            helmet_top = max(0, y)
            helmet_bottom = y + int(min(h * 0.5, h * 0.35))
            helmet_left = x
            helmet_right = min(bgr_image.shape[1], x + w)

            helmet_roi = bgr_image[helmet_top:helmet_bottom, helmet_left:helmet_right]
            helmet_score = self._helmet_score_from_region(helmet_roi)
            helmet_skin_ratio = self._detect_skin_ratio(cv2.cvtColor(helmet_roi, cv2.COLOR_BGR2RGB)) if helmet_roi.size else 0.0

            # IMPROVED: Stricter upper body detection - same logic as face detection
            # This is fallback detection, so be even more conservative
            if helmet_score > 0.60:
                # Very strong helmet features
                face_helmet = True
                confidence = round(helmet_score, 3)
            elif helmet_score < 0.15:
                # Very low helmet score
                face_helmet = False
                confidence = round(0.05, 3)
            elif helmet_skin_ratio > 0.40:
                # High skin ratio in upper body region = likely faces/hair, not helmet
                # Be VERY strict here - require helmet_score > 0.65
                face_helmet = helmet_score > 0.65
                confidence = round(helmet_score, 3)
            elif helmet_skin_ratio < 0.08:
                # Very low skin = likely helmet material
                face_helmet = helmet_score > 0.35
                confidence = round(helmet_score + 0.15, 3)
            else:
                # Moderate skin ratio
                face_helmet = helmet_score > 0.50
                confidence = round(helmet_score, 3)

            people.append({
                'face': (int(x), int(y), int(w), int(h)),
                'helmet': face_helmet,
                'confidence': confidence,
                'helmet_score': round(helmet_score, 3),
                'helmet_skin_ratio': round(helmet_skin_ratio, 3)
            })

        return people

    def _helmet_score_from_region(self, bgr_region):
        """Estimate helmet likelihood for a region above the face"""
        if bgr_region is None or bgr_region.size == 0:
            return 0.0

        # Reject very small area as unreliable
        if bgr_region.shape[0] < 20 or bgr_region.shape[1] < 20:
            return 0.0

        hsv = cv2.cvtColor(bgr_region, cv2.COLOR_BGR2HSV)
        gray = cv2.cvtColor(bgr_region, cv2.COLOR_BGR2GRAY)

        # Skin detection - but not absolute filter since helmets can show skin
        skin_ratio = self._detect_skin_ratio(cv2.cvtColor(bgr_region, cv2.COLOR_BGR2RGB))
        if skin_ratio > 0.60:
            # Very high skin = likely NOT helmet region
            return 0.0

        # Dark helmet colors
        lower_dark = np.array([0, 0, 0])
        upper_dark = np.array([180, 255, 100])
        dark_mask = cv2.inRange(hsv, lower_dark, upper_dark)
        dark_ratio = np.mean(dark_mask > 0)

        # Hard hat/safety colors 
        lower_bright = np.array([10, 40, 150])
        upper_bright = np.array([50, 255, 255])
        bright_mask = cv2.inRange(hsv, lower_bright, upper_bright)
        bright_ratio = np.mean(bright_mask > 0)

        # Metallic/reflective surfaces
        rgb = cv2.cvtColor(bgr_region, cv2.COLOR_BGR2RGB)
        light_mask = cv2.inRange(rgb, np.array([160, 160, 160]), np.array([255, 255, 255]))
        light_reflect_ratio = np.mean(light_mask > 0)

        # Smoothness analysis - helmets are smooth, hair is textured
        laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()

        # Color uniformity - helmets are uniform, hair is varied
        hue_std = np.std(hsv[:, :, 0])
        sat_std = np.std(hsv[:, :, 1])
        val_std = np.std(hsv[:, :, 2])

        score = 0.0
        
        # Score dark and bright colors
        if dark_ratio > 0.22:
            score += 0.45
        elif dark_ratio > 0.14:
            score += 0.28
        elif dark_ratio > 0.08:
            score += 0.15

        if bright_ratio > 0.16:
            score += 0.35
        elif bright_ratio > 0.10:
            score += 0.20

        if light_reflect_ratio > 0.08:
            score += 0.15

        # Smooth surface bonus (helmets are smooth)
        if 20 <= laplacian_var <= 150:
            score += 0.15
        elif laplacian_var > 150:
            score += 0.25

        # Color uniformity bonus (helmets are uniform)
        if hue_std < 40 and sat_std < 70:
            score += 0.15
        
        # Texture variation penalty (high = hair, not helmet)
        if hue_std > 60 or sat_std > 110 or val_std > 120:
            score -= 0.20
        elif hue_std > 45 or sat_std > 85:
            score -= 0.10

        # CRITICAL: Penalize high skin ratio - if lots of skin is visible, fewer helmet features
        # Dark hair on faces tests positive for dark_ratio, so we need to discount those
        if skin_ratio > 0.35:
            # High skin = likely faces, not helmets - heavily discount
            score *= 0.5  # Cut score in half if lots of skin visible
        elif skin_ratio > 0.20:
            # Moderate skin = some face visible - moderate discount
            score *= 0.75  # Reduce by 25%

        score = np.clip(score, 0.0, 1.0)

        return score

    def _analyze_head_region(self, img_array):
        """Advanced helmet detection using multiple analysis techniques"""
        try:
            h, w = img_array.shape[:2]

            # Define head region (upper 60% of image)
            head_region = img_array[:int(h * 0.6), :]

            # Convert to different color spaces for analysis
            hsv = cv2.cvtColor(head_region, cv2.COLOR_RGB2HSV)
            gray = cv2.cvtColor(head_region, cv2.COLOR_RGB2GRAY)
            lab = cv2.cvtColor(head_region, cv2.COLOR_RGB2LAB)

            # Skin detection to avoid misclassifying faces as helmets
            skin_ratio = self._detect_skin_ratio(head_region)
            dark_mask = cv2.inRange(hsv, np.array([0, 0, 0]), np.array([180, 255, 100]))  # Expanded dark range
            bright_mask = cv2.inRange(hsv, np.array([10, 40, 140]), np.array([50, 255, 255]))  # Expanded bright range
            dark_ratio = np.mean(dark_mask > 0)
            bright_ratio = np.mean(bright_mask > 0)

            # Robust helmet region candidate focused on upper-center area (less background noise)
            candidate_top = int(max(0, head_region.shape[0] * 0.05))
            candidate_bottom = int(min(head_region.shape[0], head_region.shape[0] * 0.45))
            candidate_left = int(max(0, w * 0.20))
            candidate_right = int(min(w, w * 0.80))
            candidate_piece = head_region[candidate_top:candidate_bottom, candidate_left:candidate_right]

            if candidate_piece.size > 0:
                candidate_hsv = cv2.cvtColor(candidate_piece, cv2.COLOR_RGB2HSV)
                candidate_gray = cv2.cvtColor(candidate_piece, cv2.COLOR_RGB2GRAY)

                candidate_skin = self._detect_skin_ratio(candidate_piece)
                candidate_dark = np.mean(cv2.inRange(candidate_hsv, np.array([0, 0, 0]), np.array([180, 255, 100])) > 0)
                candidate_bright = np.mean(cv2.inRange(candidate_hsv, np.array([10, 40, 140]), np.array([50, 255, 255])) > 0)
                candidate_laplacian = cv2.Laplacian(candidate_gray, cv2.CV_64F).var()
                candidate_edges = np.mean(cv2.Canny(candidate_gray, 50, 120) > 0)

                # STRICT: Only trigger if absolutely certain - not just dark + no skin
                # Require very specific helmet features
                if candidate_skin < 0.25 and (candidate_dark > 0.18 or candidate_bright > 0.15) and candidate_laplacian > 15 and 0.04 < candidate_edges < 0.40:
                    return 0.88

            # IMPROVED: More careful helmet detection - high skin = MUCH lower threshold for helmet
            if skin_ratio < 0.50 and (dark_ratio > 0.10 or bright_ratio > 0.08):
                # Some helmet-like colors detected
                
                if skin_ratio > 0.38:
                    # Very high skin ratio - many faces visible - be EXTREMELY strict
                    if dark_ratio > 0.35 or (bright_ratio > 0.22):
                        return 0.58  # Extremely high threshold needed
                    return 0.01  # Almost certainly just hair/faces
                elif skin_ratio > 0.25:
                    # High skin - be strict
                    if dark_ratio > 0.28 or bright_ratio > 0.22:
                        return 0.52
                    return 0.05
                else:
                    # Lower skin ratio - helmet more likely
                    if dark_ratio > 0.18 or bright_ratio > 0.16:
                        return 0.75
                    return 0.30

            if skin_ratio > 0.45 and dark_ratio < 0.14 and bright_ratio < 0.11:
                # Very high skin + insufficient helmet colors = definitely NO HELMET
                return 0.01

            # Absolute helmet rule: low skin + strong helmet color coverage
            if skin_ratio < 0.22 and (dark_ratio > 0.24 or bright_ratio > 0.18) and (dark_ratio + bright_ratio) > 0.30:
                return 0.82

            # Absolute no-helmet rule: very high skin coverage and very low helmet colors  
            if skin_ratio > 0.42 and dark_ratio < 0.08 and bright_ratio < 0.06:
                return 0.02

            # Strong helmet signal: if skin is low AND colors are strong
            if skin_ratio < 0.24 and (dark_ratio > 0.20 or bright_ratio > 0.18) and (dark_ratio + bright_ratio) > 0.30:
                return 0.76

            person_roi = self._extract_foreground_region(head_region)
            if person_roi is not None:
                person_skin_ratio = self._detect_skin_ratio(person_roi)
                person_hsv = cv2.cvtColor(person_roi, cv2.COLOR_RGB2HSV)
                person_dark = np.mean(cv2.inRange(person_hsv, np.array([0, 0, 0]), np.array([180, 255, 100])) > 0)
                person_bright = np.mean(cv2.inRange(person_hsv, np.array([10, 40, 140]), np.array([50, 255, 255])) > 0)

                if person_skin_ratio > 0.30 and person_dark < 0.12 and person_bright < 0.10:
                    # clear face-like object with low helmet color
                    return 0.15

                if person_skin_ratio < 0.25 and person_dark > 0.10:
                    # Strong helmet color with low skin presence
                    return 0.80 if person_dark > 0.18 else 0.70

                if person_dark > 0.10 and person_bright > 0.08:
                    return 0.75

            # Analysis 1: Color-based helmet detection
            color_score = self._analyze_helmet_colors(hsv, lab)

            # Analysis 2: Shape-based helmet detection
            shape_score = self._analyze_helmet_shapes(gray)

            # Analysis 3: Texture analysis (helmets have smooth surfaces)
            texture_score = self._analyze_helmet_texture(gray)

            # Analysis 4: Edge analysis (helmets have characteristic edges)
            edge_score = self._analyze_helmet_edges(gray)

            # Combine all scores with weights
            total_score = (
                color_score * 0.35 +    # Color is important but not everything
                shape_score * 0.45 +    # Shape is most important for helmets
                texture_score * 0.15 +  # Texture helps distinguish
                edge_score * 0.05       # Edge analysis for refinement
            )

            # Apply balanced confidence mapping
            if total_score < 0.12:
                confidence = 0.1  # Very low = no helmet
            elif total_score < 0.22:
                confidence = 0.16  # Low = likely no helmet
            elif total_score < 0.38:
                confidence = 0.30  # Uncertain
            elif total_score < 0.52:
                confidence = 0.62  # Moderate = possible helmet
            elif total_score < 0.66:
                confidence = 0.78  # Good = helmet
            else:
                confidence = 0.92  # High = definite helmet

            # Safety bias: still avoid false positives in strong skin zones
            if skin_ratio > 0.28 and total_score < 0.45:
                confidence = 0.20

            # Final helmet override: if head region has strong helmet-like colors with low skin, force helmet
            if skin_ratio < 0.35 and (dark_ratio > 0.25 or bright_ratio > 0.20) and total_score > 0.25:
                confidence = max(confidence, 0.85)

            # Ultimate fallback: if any helmet-like features present, lean towards helmet
            if total_score > 0.3 and skin_ratio < 0.4:
                confidence = max(confidence, 0.75)

            # Final boost for webcam: if low skin and helmet colors present, force high confidence
            if skin_ratio < 0.4 and (dark_ratio > 0.1 or bright_ratio > 0.08):
                confidence = max(confidence, 0.75)

            return confidence

        except Exception as e:
            print(f"Analysis error: {e}")
            return 0.2  # Default to no helmet on error

    def _analyze_helmet_colors(self, hsv, lab):
        """Analyze colors typical of helmets"""
        score = 0.0

        # Helmets are often dark (black, navy, dark gray)
        lower_dark = np.array([0, 0, 0])
        upper_dark = np.array([180, 255, 60])  # Very dark colors
        dark_mask = cv2.inRange(hsv, lower_dark, upper_dark)

        # Helmets can also be bright (white, yellow safety helmets)
        lower_bright = np.array([0, 0, 200])
        upper_bright = np.array([180, 30, 255])  # Bright colors
        bright_mask = cv2.inRange(hsv, lower_bright, upper_bright)

        # Calculate percentages
        total_pixels = hsv.shape[0] * hsv.shape[1]
        dark_pixels = np.sum(dark_mask > 0)
        bright_pixels = np.sum(bright_mask > 0)

        dark_ratio = dark_pixels / total_pixels
        bright_ratio = bright_pixels / total_pixels

        # Score based on helmet-typical colors
        if dark_ratio > 0.2:  # Significant dark area
            score += 0.6
        elif dark_ratio > 0.1:
            score += 0.3

        if bright_ratio > 0.15:  # Significant bright area (safety helmets)
            score += 0.4
        elif bright_ratio > 0.05:
            score += 0.2

        # Check for uniform color distribution (helmets are often uniform)
        if score > 0.3:
            # Additional check for color uniformity
            uniformity = self._check_color_uniformity(hsv)
            score += uniformity * 0.2

        return min(score, 1.0)

    def _analyze_helmet_shapes(self, gray):
        """Analyze shapes that are characteristic of helmets"""
        score = 0.0

        # Apply preprocessing
        blurred = cv2.GaussianBlur(gray, (3, 3), 0)
        edges = cv2.Canny(blurred, 30, 100)

        # Find contours
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        best_helmet_score = 0.0

        for contour in contours:
            area = cv2.contourArea(contour)
            if area < 500:  # Too small for a helmet
                continue
            if area > 50000:  # Too large
                continue

            # Get bounding rectangle
            x, y, w, h = cv2.boundingRect(contour)
            aspect_ratio = float(w) / h if h > 0 else 0

            # Helmets are roughly circular or oval, but not too elongated
            if 0.4 <= aspect_ratio <= 2.2:  # More permissive aspect ratio for test images
                shape_score = 0.15  # Start moderate

                # Check solidity (filled vs hollow) - helmets are solid
                hull = cv2.convexHull(contour)
                hull_area = cv2.contourArea(hull)
                solidity = area / hull_area if hull_area > 0 else 0

                if solidity > 0.75:  # Solid shape (helmet characteristic)
                    shape_score += 0.25

                # Check circularity - helmets are somewhat circular
                perimeter = cv2.arcLength(contour, True)
                circularity = 4 * np.pi * area / (perimeter * perimeter) if perimeter > 0 else 0

                if circularity > 0.4:  # Reasonably circular
                    shape_score += 0.25

                # Size check - helmets are reasonably sized
                if 100 < area < 10000:  # Reasonable size range
                    shape_score += 0.2

                # Position check (should be in upper-middle part of head region)
                center_y = y + h/2
                center_x = x + w/2
                if center_y < gray.shape[0] * 0.8 and center_x > gray.shape[1] * 0.2 and center_x < gray.shape[1] * 0.8:
                    shape_score += 0.1

                best_helmet_score = max(best_helmet_score, shape_score)
        return min(best_helmet_score, 1.0)

    def _analyze_helmet_texture(self, gray):
        """Analyze texture - helmets tend to have smooth surfaces"""
        # Calculate variance of Laplacian (blur detection)
        laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()

        # Helmets are relatively smooth but not too blurry
        if laplacian_var > 50:  # Sharp enough
            return 0.3
        elif laplacian_var > 20:  # Moderately sharp
            return 0.2
        else:  # Too blurry
            return 0.1

    def _analyze_helmet_edges(self, gray):
        """Analyze edge patterns characteristic of helmets"""
        edges = cv2.Canny(gray, 50, 150)

        # Count edge pixels
        edge_pixels = np.sum(edges > 0)
        total_pixels = edges.size
        edge_ratio = edge_pixels / total_pixels

        # Helmets have moderate edge content
        if 0.05 <= edge_ratio <= 0.25:
            return 0.4
        elif 0.02 <= edge_ratio <= 0.35:
            return 0.2
        else:
            return 0.1

    def _check_color_uniformity(self, hsv):
        """Check if colors are relatively uniform (helmet characteristic)"""
        # Calculate standard deviation of hue and saturation
        hue_std = np.std(hsv[:, :, 0])
        sat_std = np.std(hsv[:, :, 1])

        # Low standard deviation = uniform color
        uniformity = 1.0 - min(hue_std / 90.0, 1.0)  # Normalize

        return uniformity

    def _detect_skin_ratio(self, rgb_region):
        """Detect the approximate skin pixel ratio in the RGB region"""
        if rgb_region is None or rgb_region.size == 0:
            return 0.0

        ycrcb = cv2.cvtColor(rgb_region, cv2.COLOR_RGB2YCrCb)
        lower_skin = np.array([0, 133, 77], dtype=np.uint8)
        upper_skin = np.array([255, 173, 127], dtype=np.uint8)
        skin_mask = cv2.inRange(ycrcb, lower_skin, upper_skin)
        return float(np.mean(skin_mask > 0))

    def _extract_foreground_region(self, rgb_region):
        """Extract the largest foreground region within RGB region"""
        if rgb_region is None or rgb_region.size == 0:
            return None

        gray = cv2.cvtColor(rgb_region, cv2.COLOR_RGB2GRAY)
        diff = cv2.absdiff(gray, np.full_like(gray, 200))
        _, mask = cv2.threshold(diff, 15, 255, cv2.THRESH_BINARY)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return None

        best = max(contours, key=cv2.contourArea)
        if cv2.contourArea(best) < (0.001 * gray.shape[0] * gray.shape[1]):
            return None

        x, y, w, h = cv2.boundingRect(best)
        return rgb_region[y:y+h, x:x+w]
    
    def detect_from_cv2_frame(self, frame):
        """Detect helmet from OpenCV frame (for webcam)"""
        try:
            # Convert BGR to RGB
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil_img = Image.fromarray(rgb_frame)
            
            if self.model is None:
                # Fallback detection using face-based image analysis
                people = self._detect_people_with_face(frame)

                if people:
                    helmet_count = sum(1 for p in people if p['helmet'])
                    no_helmet_count = len(people) - helmet_count
                    helmet_confidence = helmet_count / len(people)
                    result_text = 'helmet' if helmet_count >= no_helmet_count else 'no_helmet'

                    annotated = frame.copy()
                    for p in people:
                        x, y, w, h = p['face']
                        color = (0, 255, 0) if p['helmet'] else (0, 0, 255)
                        cv2.rectangle(annotated, (x, y), (x + w, y + h), color, 2)
                        cv2.putText(annotated, f"{'Helmet' if p['helmet'] else 'No Helmet'} {p['confidence']:.2f}",
                                    (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

                    return {
                        'result': result_text,
                        'confidence': round(helmet_confidence, 3),
                        'helmet_detected': helmet_count > no_helmet_count,
                        'frame': annotated,
                        'num_detections': len(people),
                        'helmet_people': helmet_count,
                        'no_helmet_people': no_helmet_count
                    }

                # fallback to simple head region analysis for no faces
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                helmet_confidence = self._analyze_head_region(rgb_frame)
                helmet_detected = helmet_confidence > 0.32  # Even more permissive for webcam
                result_text = 'helmet' if helmet_detected else 'no_helmet'

                return {
                    'result': result_text,
                    'confidence': helmet_confidence,
                    'helmet_detected': helmet_detected,
                    'frame': self._draw_fallback_detection(rgb_frame,
                        {'helmet_detected': helmet_detected, 'confidence': helmet_confidence}),
                    'num_detections': 1,
                    'helmet_people': 1 if helmet_detected else 0,
                    'no_helmet_people': 0 if helmet_detected else 1
                }
            
            # Run inference with lower confidence and more permissive IOU, for live webcam individual detections.
            results = self.model(pil_img, conf=0.05, iou=0.2)
            
            # Parse results
            detections = results[0].boxes if len(results[0].boxes) > 0 else []
            
            helmet_count = 0
            no_helmet_count = 0
            annotated_frame = frame.copy()
            
            helmet_ids = self.helmet_class_ids if hasattr(self, 'helmet_class_ids') else {0}
            no_helmet_ids = self.no_helmet_class_ids if hasattr(self, 'no_helmet_class_ids') else {1}

            # Draw boxes on frame
            for detection in detections:
                x1, y1, x2, y2 = map(int, detection.xyxy[0].tolist())
                confidence = detection.conf.item()
                cls = int(detection.cls.item())

                if cls in helmet_ids:
                    helmet_count += 1
                    label = f"Helmet {confidence:.2f}"
                    color = (0, 255, 0)
                elif cls in no_helmet_ids:
                    no_helmet_count += 1
                    label = f"No Helmet {confidence:.2f}"
                    color = (0, 0, 255)
                elif cls == 0:
                    helmet_count += 1
                    label = f"Helmet {confidence:.2f}"
                    color = (0, 255, 0)
                else:
                    label = f"Class {cls} {confidence:.2f}"
                    color = (255, 255, 0)

                cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), color, 2)
                cv2.putText(annotated_frame, label, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
            
            # If no object detections, use fallback and advanced head analysis for webcam stability.
            if helmet_count == 0 and no_helmet_count == 0:
                fallback_conf = self._analyze_head_region(rgb_frame)
                if fallback_conf > 0.55:
                    return {
                        'result': 'helmet',
                        'confidence': fallback_conf,
                        'helmet_detected': True,
                        'frame': self._draw_fallback_detection(frame, {'helmet_detected': True, 'confidence': fallback_conf}),
                        'num_detections': 1,
                        'helmet_people': 1,
                        'no_helmet_people': 0,
                        'debug': {'fallback_head_confidence': float(fallback_conf), 'detections_total': 0}
                    }
                # if still uncertain, go to existing fallback path
                return self._fallback_detect_from_cv2_frame(frame)

            total_people = helmet_count + no_helmet_count
            result = 'helmet' if helmet_count > no_helmet_count else 'no_helmet'
            confidence = helmet_count / total_people if total_people > 0 else 0.5

            # fallback adjustment for strong head analysis
            if result == 'no_helmet':
                fallback_confidence = self._analyze_head_region(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                if fallback_confidence > 0.62:
                    result = 'helmet'
                    confidence = max(confidence, fallback_confidence)

            return {
                'result': result,
                'confidence': confidence,
                'helmet_detected': result == 'helmet',
                'frame': annotated_frame,
                'num_detections': total_people,
                'helmet_people': helmet_count,
                'no_helmet_people': no_helmet_count,
                'debug': {
                    'helmet_class_ids': list(helmet_ids),
                    'no_helmet_class_ids': list(no_helmet_ids),
                    'detections_total': len(detections),
                    'fallback_head_confidence': float(fallback_confidence) if 'fallback_confidence' in locals() else None
                }
            }
        
        except Exception as e:
            print(f"Webcam detection error: {e}")
            return {'result': 'error', 'message': str(e), 'frame': frame}
    
    def _fallback_detect_from_cv2_frame(self, frame):
        """Fallback detection for cv2 frame when model fails"""
        try:
            # Use the existing fallback logic
            people = self._detect_people_with_face(frame)

            if people:
                helmet_count = sum(1 for p in people if p['helmet'])
                no_helmet_count = len(people) - helmet_count
                helmet_confidence = helmet_count / len(people)
                result_text = 'helmet' if helmet_count >= no_helmet_count else 'no_helmet'

                annotated = frame.copy()
                for p in people:
                    x, y, w, h = p['face']
                    color = (0, 255, 0) if p['helmet'] else (0, 0, 255)
                    cv2.rectangle(annotated, (x, y), (x + w, y + h), color, 2)
                    cv2.putText(annotated, f"{'Helmet' if p['helmet'] else 'No Helmet'} {p['confidence']:.2f}",
                                (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

                return {
                    'result': result_text,
                    'confidence': round(helmet_confidence, 3),
                    'helmet_detected': helmet_count > no_helmet_count,
                    'frame': annotated,
                    'num_detections': len(people),
                    'helmet_people': helmet_count,
                    'no_helmet_people': no_helmet_count
                }

            # fallback to simple head region analysis for no faces
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            helmet_confidence = self._analyze_head_region(rgb_frame)
            helmet_detected = helmet_confidence > 0.22  # Even more permissive for webcam

            # Extra hard override: if upper 40% has strong helmet color and low skin, force helmet.
            h, w = rgb_frame.shape[:2]
            top_chunk = rgb_frame[:int(h * 0.45), int(w * 0.2):int(w * 0.8)]
            hsv_chunk = cv2.cvtColor(top_chunk, cv2.COLOR_RGB2HSV)
            skin_chunk = self._detect_skin_ratio(top_chunk)
            dark_chunk = np.mean(cv2.inRange(hsv_chunk, np.array([0,0,0]), np.array([180,255,80])) > 0)
            bright_chunk = np.mean(cv2.inRange(hsv_chunk, np.array([20,40,180]), np.array([40,255,255])) > 0)
            if skin_chunk < 0.32 and (dark_chunk > 0.17 or bright_chunk > 0.13):
                helmet_detected = True
                helmet_confidence = max(helmet_confidence, 0.88)
                result_text = 'helmet'

            if not helmet_detected and skin_chunk > 0.28 and dark_chunk < 0.09 and bright_chunk < 0.09:
                helmet_detected = False
                helmet_confidence = min(helmet_confidence, 0.25)
                result_text = 'no_helmet'

            result_text = 'helmet' if helmet_detected else 'no_helmet'

            return {
                'result': result_text,
                'confidence': helmet_confidence,
                'helmet_detected': helmet_detected,
                'frame': self._draw_fallback_detection(rgb_frame,
                    {'helmet_detected': helmet_detected, 'confidence': helmet_confidence}),
                'num_detections': 1,
                'helmet_people': 1 if helmet_detected else 0,
                'no_helmet_people': 0 if helmet_detected else 1
            }
        except Exception as e:
            print(f"Fallback cv2 detection error: {e}")
            return {
                'result': 'no_helmet',
                'confidence': 0.5,
                'helmet_detected': False,
                'frame': frame,
                'num_detections': 0,
                'helmet_people': 0,
                'no_helmet_people': 0
            }
    
    def _draw_fallback_detection(self, frame, detection_result):
        """Draw fallback detection on frame"""
        annotated_frame = frame.copy()
        h, w = frame.shape[:2]
        
        # Draw status text
        text = "HELMET DETECTED" if detection_result['helmet_detected'] else "NO HELMET"
        color = (0, 255, 0) if detection_result['helmet_detected'] else (0, 0, 255)
        
        # Draw semi-transparent background for text
        cv2.rectangle(annotated_frame, (10, 10), (400, 60), (0, 0, 0), -1)
        cv2.putText(annotated_frame, text, (20, 45), cv2.FONT_HERSHEY_SIMPLEX, 1.2, color, 2)
        cv2.putText(annotated_frame, f"Confidence: {detection_result['confidence']:.2f}", (20, 80), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 1)
        
        return annotated_frame

    def detect_from_video(self, video_path):
        """Enhanced video detection with individual person counting"""
        try:
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                return {'error': 'Unable to open video file.'}

            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
            fps = cap.get(cv2.CAP_PROP_FPS) or 30

            # Process frames with intelligent sampling
            frame_interval = max(1, int(fps / 2))  # Process 2 frames per second for efficiency
            frame_count = 0
            processed_frames = 0

            helmet_detections = []
            no_helmet_detections = []

            print(f"[INFO] Processing video: {total_frames} frames at {fps:.1f} FPS")

            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                frame_count += 1

                # Sample frames intelligently
                if frame_count % frame_interval == 0:
                    processed_frames += 1

                    try:
                        # Detect helmets in this frame
                        result = self.detect_from_cv2_frame(frame)

                        # Accumulate counts - take max per frame to estimate total people
                        current_helmets = result.get('helmet_people', 0)
                        current_no_helmets = result.get('no_helmet_people', 0)
                        
                        if current_helmets > 0 or current_no_helmets > 0:
                            helmet_detections.append({
                                'frame': frame_count,
                                'helmets': current_helmets,
                                'no_helmets': current_no_helmets,
                                'confidence': result.get('confidence', 0.0)
                            })

                        # Progress update
                        if processed_frames % 10 == 0:
                            print(f"[INFO] Processed {processed_frames} frames...")

                    except Exception as e:
                        print(f"[WARNING] Frame {frame_count} processing error: {e}")
                        continue

            cap.release()

            # Analyze detections for counting
            if helmet_detections:
                # Take the maximum counts across all frames to estimate total people
                max_helmets = max(d['helmets'] for d in helmet_detections)
                max_no_helmets = max(d['no_helmets'] for d in helmet_detections)
                avg_helmet_confidence = np.mean([d['confidence'] for d in helmet_detections])
            else:
                max_helmets = 0
                max_no_helmets = 0
                avg_helmet_confidence = 0.0

            # If no detections at all, assume fallback
            if max_helmets == 0 and max_no_helmets == 0:
                max_no_helmets = 1  # Assume at least 1 person

            total_people_estimate = max_helmets + max_no_helmets
            helmet_percentage = (max_helmets / total_people_estimate * 100) if total_people_estimate > 0 else 0
            no_helmet_percentage = (max_no_helmets / total_people_estimate * 100) if total_people_estimate > 0 else 0

            result = {
                'total_helmets': max_helmets,
                'total_no_helmets': max_no_helmets,
                'total_people': total_people_estimate,
                'helmet_percentage': round(helmet_percentage, 1),
                'no_helmet_percentage': round(no_helmet_percentage, 1),
                'frames_processed': processed_frames,
                'total_video_frames': total_frames,
                'processing_ratio': f"{processed_frames}/{total_frames}",
                'fps': float(fps),
                'avg_helmet_confidence': round(avg_helmet_confidence, 3),
                'avg_no_helmet_confidence': 0.0,  # Not calculated
                'detection_summary': {
                    'max_helmet_frames': max_helmets,
                    'max_no_helmet_frames': max_no_helmets,
                    'detections': helmet_detections[-5:]  # Last 5 frame detections
                }
            }

            print(f"[SUCCESS] Video analysis complete: {max_helmets} with helmets, {max_no_helmets} without helmets")
            return result

        except Exception as e:
            print(f"[ERROR] detect_from_video: {e}")
            import traceback
            traceback.print_exc()
            return {'error': str(e)}


# Global detector instance
detector = None

def get_detector():
    """Get or create detector instance"""
    global detector
    if detector is None:
        detector = HelmetDetector()
    return detector
