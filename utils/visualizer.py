"""
utils/visualizer.py
--------------------
OpenCV drawing helpers for the main video window.
"""

import cv2
import numpy as np
from typing import Dict
import config


def draw_signal_hud(frame: np.ndarray, signal_states: Dict[str, str]) -> np.ndarray:
    """Draw a compact HUD showing all signal states."""
    colors = {
        "GREEN":   (0, 220, 80),
        "YELLOW":  (0, 200, 255),
        "RED":     (0, 50, 220),
        "ALL_RED": (120, 120, 120),
    }
    x, y = 10, 10
    for lane, state in signal_states.items():
        col = colors.get(state, (200, 200, 200))
        cv2.rectangle(frame, (x, y), (x + 160, y + 26), (20, 20, 30), -1)
        cv2.rectangle(frame, (x, y), (x + 160, y + 26), col, 1)
        cv2.putText(frame, f"{lane}: {state}", (x + 6, y + 18),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.52, col, 1)
        y += 32
    return frame


def draw_speed_lines(frame: np.ndarray) -> np.ndarray:
    """Draw calibration lines."""
    h, w = frame.shape[:2]
    cv2.line(frame, (0, config.SPEED_CALIB_LINE_1_Y), (w, config.SPEED_CALIB_LINE_1_Y),
             (180, 180, 0), 1)
    cv2.line(frame, (0, config.SPEED_CALIB_LINE_2_Y), (w, config.SPEED_CALIB_LINE_2_Y),
             (180, 180, 0), 1)
    cv2.putText(frame, f"Calib: {config.SPEED_CALIB_DISTANCE_M}m",
                (6, config.SPEED_CALIB_LINE_1_Y - 5),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (180, 180, 0), 1)
    return frame


def draw_fps(frame: np.ndarray, fps: float) -> np.ndarray:
    h, w = frame.shape[:2]
    cv2.putText(frame, f"FPS: {fps:.1f}", (w - 125, 26),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 200), 2)
    return frame


def draw_traffic_hud(
    frame: np.ndarray,
    active_vehicles: int,
    total_unique: int,
    density_level: str,
    class_counts: Dict[str, int],
    source_label: str = "",
) -> np.ndarray:
    """Draw overall vehicle count, cumulative count, and traffic density HUD."""
    h, w = frame.shape[:2]
    panel_w = 320
    panel_h = 112 if source_label else 90
    x1 = max(10, w - panel_w - 10)
    y1 = 36

    overlay = frame.copy()
    cv2.rectangle(overlay, (x1, y1), (x1 + panel_w, y1 + panel_h), (18, 22, 32), -1)
    cv2.addWeighted(overlay, 0.72, frame, 0.28, 0, frame)

    density_colors = {
        "LOW":    (0, 220, 80),
        "MEDIUM": (0, 200, 255),
        "HIGH":   (0, 60, 240),
    }
    d_col = density_colors.get(density_level.upper(), (200, 200, 200))
    cv2.rectangle(frame, (x1, y1), (x1 + panel_w, y1 + panel_h), d_col, 1)

    cv2.putText(
        frame,
        f"Active: {active_vehicles}   Total Tracked: {total_unique}",
        (x1 + 10, y1 + 24),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (255, 255, 255),
        1,
    )
    cv2.putText(
        frame,
        f"Traffic Density: {density_level.upper()}",
        (x1 + 10, y1 + 50),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.58,
        d_col,
        2,
    )

    summary_parts = [
        f"{k[:4].capitalize()}:{v}"
        for k, v in class_counts.items()
        if v > 0
    ]
    breakdown = " ".join(summary_parts) if summary_parts else "No detections"
    cv2.putText(
        frame,
        breakdown[:36],
        (x1 + 10, y1 + 76),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.46,
        (190, 205, 220),
        1,
    )

    if source_label:
        cv2.putText(
            frame,
            source_label[:38],
            (x1 + 10, y1 + 98),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.44,
            (150, 200, 230),
            1,
        )

    return frame


def draw_violation_alert(frame: np.ndarray, track_id: int, speed: float) -> np.ndarray:
    h, w = frame.shape[:2]
    msg = f"SPEED ALERT  #{track_id}  {speed:.0f} km/h"
    cv2.rectangle(frame, (0, h - 40), (w, h), (0, 0, 180), -1)
    cv2.putText(frame, msg, (10, h - 12),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    return frame
