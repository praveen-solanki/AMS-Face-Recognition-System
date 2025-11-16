"""
Face Recognition Service using DeepFace
Works without dlib - uses VGG-Face, Facenet, or other backends
"""
import cv2
import numpy as np
from deepface import DeepFace
import os
import tempfile

class FaceRecognitionService:
    def __init__(self, model_name='Facenet', distance_metric='cosine'):
        """
        Initialize face recognition with DeepFace
        model_name: 'VGG-Face', 'Facenet', 'Facenet512', 'OpenFace', 'DeepFace', 'DeepID', 'ArcFace', 'Dlib', 'SFace'
        distance_metric: 'cosine', 'euclidean', 'euclidean_l2'
        """
        self.model_name = model_name
        self.distance_metric = distance_metric
        self.threshold = 0.4  # For Facenet with cosine distance
        
    def encode_face_from_image(self, image_path):
        """
        Generate face embedding from image file
        Returns embedding vector
        """
        try:
            # Extract embedding using DeepFace
            embedding_objs = DeepFace.represent(
                img_path=image_path,
                model_name=self.model_name,
                enforce_detection=True,
                detector_backend='opencv'
            )
            
            if embedding_objs and len(embedding_objs) > 0:
                # Get the first face embedding
                embedding = embedding_objs[0]['embedding']
                return np.array(embedding)
            return None
            
        except Exception as e:
            print(f"Error encoding face: {e}")
            return None
    
    def encode_face_from_bytes(self, image_bytes):
        """Generate face encoding from image bytes"""
        try:
            # Save bytes to temporary file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as tmp_file:
                tmp_file.write(image_bytes)
                tmp_path = tmp_file.name
            
            # Get encoding
            encoding = self.encode_face_from_image(tmp_path)
            
            # Clean up
            os.unlink(tmp_path)
            
            return encoding
            
        except Exception as e:
            print(f"Error encoding face from bytes: {e}")
            return None
    
    def compare_faces(self, encoding1, encoding2):
        """
        Compare two face encodings
        Returns distance (lower is more similar)
        """
        try:
            if self.distance_metric == 'cosine':
                # Cosine similarity
                dot_product = np.dot(encoding1, encoding2)
                norm1 = np.linalg.norm(encoding1)
                norm2 = np.linalg.norm(encoding2)
                distance = 1 - (dot_product / (norm1 * norm2))
            elif self.distance_metric == 'euclidean':
                distance = np.linalg.norm(encoding1 - encoding2)
            else:  # euclidean_l2
                distance = np.linalg.norm(encoding1 - encoding2) / np.sqrt(len(encoding1))
            
            return distance
        except Exception as e:
            print(f"Error comparing faces: {e}")
            return float('inf')
    
    def recognize_face(self, face_encoding, known_encodings, known_ids):
        """
        Recognize face by comparing with known encodings
        Returns student info if match found, None otherwise
        """
        if not known_encodings:
            return None
        
        best_distance = float('inf')
        best_match_idx = -1
        
        # Compare with all known faces
        for idx, known_encoding in enumerate(known_encodings):
            distance = self.compare_faces(face_encoding, np.array(known_encoding))
            
            if distance < best_distance:
                best_distance = distance
                best_match_idx = idx
        
        # Check if best match is below threshold
        if best_distance <= self.threshold and best_match_idx >= 0:
            return {
                **known_ids[best_match_idx],
                'confidence': 1 - best_distance,
                'distance': best_distance
            }
        
        return None
    
    def verify_face(self, image_path1, image_path2):
        """
        Verify if two images contain the same person
        """
        try:
            result = DeepFace.verify(
                img1_path=image_path1,
                img2_path=image_path2,
                model_name=self.model_name,
                distance_metric=self.distance_metric,
                enforce_detection=True,
                detector_backend='opencv'
            )
            return result['verified'], result['distance']
        except Exception as e:
            print(f"Error verifying faces: {e}")
            return False, float('inf')
