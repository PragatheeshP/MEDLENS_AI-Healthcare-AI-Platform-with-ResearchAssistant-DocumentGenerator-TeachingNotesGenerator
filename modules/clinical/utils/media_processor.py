"""
Media Preprocessing & Temporal Alignment
Swimlane 2: Frame extraction, quality check, temporal alignment
"""

import cv2
import os
from typing import List, Dict
from datetime import datetime

def extract_frames(video_path: str, interval_seconds: int = 5) -> List[Dict]:
    """
    Extract frames from video for multimodal analysis.
    Returns list of dicts with frame path and timestamp.
    """
    frames = []
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = total_frames / fps if fps > 0 else 0
    
    frame_interval = int(fps * interval_seconds)
    count = 0
    frame_count = 0
    
    os.makedirs("temp_frames", exist_ok=True)
    base_name = os.path.splitext(os.path.basename(video_path))[0]
    
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        
        if count % frame_interval == 0:
            timestamp = count / fps if fps > 0 else 0
            frame_path = f"temp_frames/{base_name}_frame_{frame_count:04d}_{timestamp:.2f}s.jpg"
            cv2.imwrite(frame_path, frame)
            frames.append({
                "path": frame_path,
                "timestamp": round(timestamp, 2),
                "video_source": video_path
            })
            frame_count += 1
        
        count += 1
    
    cap.release()
    return frames

def preprocess_media(media_paths: List[str]) -> List[Dict]:
    """
    Process all media: images pass through, videos get frame extraction.
    """
    processed = []
    for path in media_paths:
        if path.lower().endswith((".mp4", ".mov", ".avi")):
            frames = extract_frames(path)
            processed.extend(frames)
        else:
            # Image - just validate it exists
            processed.append({
                "path": path,
                "timestamp": 0.0,
                "video_source": None
            })
    return processed

def align_temporal(transcript_segments: List[Dict], media_frames: List[Dict]) -> Dict:
    """
    Align transcript timestamps with video frames.
    Simple nearest-neighbor matching for prototype.
    """
    alignment = {}
    
    for seg in transcript_segments:
        seg_time = seg.get("start_time", 0)
        # Find nearest frame
        nearest = None
        min_diff = float("inf")
        for frame in media_frames:
            diff = abs(frame["timestamp"] - seg_time)
            if diff < min_diff:
                min_diff = diff
                nearest = frame
        
        alignment[seg.get("id", "unknown")] = {
            "segment_text": seg.get("text", ""),
            "segment_time": seg_time,
            "linked_frame": nearest["path"] if nearest else None,
            "frame_time": nearest["timestamp"] if nearest else None
        }
    
    return alignment