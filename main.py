"""
main.py — SmartTrafficAI Entry Point
======================================
Combines:
  • YOLOv8 detection + tracking  (from FYP-ITMS)
  • Speed estimation + LOS KPIs  (from SimJam ComputerVision)
  • Adaptive signal control       (enhanced FYP-ITMS logic)
  • Emergency preemption          (new)
  • Real-time web dashboard       (new)
  • CSV export for planning       (from SimJam)

Usage:
  python main.py                  # full system
  python main.py --mode analytics # detection + analytics, no signal control
  python main.py --mode dashboard # only show dashboard (needs another instance running)
  python main.py --heatmap        # enable heatmap overlay (slower)
  python main.py --no-dashboard   # disable web dashboard
"""

import argparse
import math
import os
import sys
import time
import threading
import cv2

import config
from core.detector       import VehicleDetector
from core.speed_estimator import SpeedEstimator
from core.zone_manager   import ZoneManager
from signal_control.signal_controller import SignalController
from signal_control.emergency_handler  import EmergencyHandler
from analytics.kpi_calculator          import KPICalculator
from analytics.csv_exporter            import CSVExporter
from analytics.heatmap                 import HeatmapOverlay
from utils.visualizer import (draw_signal_hud, draw_speed_lines,
                               draw_fps, draw_traffic_hud,
                               draw_violation_alert)
from utils.logger import log

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))


# ─────────────────────────────────────────────────────────────────────────────
def parse_args():
    p = argparse.ArgumentParser(description="SmartTrafficAI")
    p.add_argument("--mode",         default="full",
                   choices=["full", "analytics", "dashboard"])
    p.add_argument("--input-mode",   default=None,
                   choices=["video", "webcam", "sumo"],
                   help="Override INPUT_MODE from config (video | webcam | sumo)")
    p.add_argument("--heatmap",      action="store_true",
                   help="Enable heatmap overlay (CPU-intensive)")
    p.add_argument("--no-dashboard", action="store_true",
                   help="Disable web dashboard")
    p.add_argument("--no-display",   action="store_true",
                   help="Disable OpenCV preview window (headless processing)")
    p.add_argument("--no-gui",       action="store_true",
                   help="Run SUMO without GUI when input-mode is sumo")
    p.add_argument("--source",       default=None,
                   help="Override VIDEO_SOURCE from config (file path, RTSP URL, or webcam index)")
    p.add_argument("--max-frames",   type=int, default=None,
                   help="Optional maximum number of frames to process before exiting")
    loop_group = p.add_mutually_exclusive_group()
    loop_group.add_argument("--loop", dest="loop", action="store_true", default=None,
                            help="Restart pre-recorded video when it reaches the end")
    loop_group.add_argument("--no-loop", dest="loop", action="store_false",
                            help="Stop when pre-recorded video reaches the end")
    return p.parse_args()


def _resolve_video_path(path_str: str) -> str:
    if os.path.isabs(path_str) or os.path.exists(path_str):
        return os.path.normpath(path_str)
    return os.path.normpath(os.path.join(PROJECT_ROOT, path_str))


def resolve_input_source(args):
    """Return (input_mode, opencv_source, is_video_file)."""
    if args.source is not None:
        raw_src = args.source.strip()
        if raw_src.isdigit():
            return "webcam", int(raw_src), False
        if raw_src.lower().startswith(("rtsp://", "http://", "https://")):
            return "video", raw_src, False
        return "video", _resolve_video_path(raw_src), True

    mode = (args.input_mode or getattr(config, "INPUT_MODE", "video")).strip().lower()
    if mode == "sumo":
        return "sumo", None, False
    if mode == "webcam":
        return "webcam", int(getattr(config, "WEBCAM_INDEX", 0)), False

    cfg_src = config.VIDEO_SOURCE
    if isinstance(cfg_src, int) or (isinstance(cfg_src, str) and cfg_src.strip().isdigit()):
        return "webcam", int(cfg_src), False

    src_str = str(cfg_src).strip()
    if src_str.lower().startswith(("rtsp://", "http://", "https://")):
        return "video", src_str, False
    return "video", _resolve_video_path(src_str), True


def classify_density(vehicle_count: int) -> str:
    """Classify traffic density into LOW / MEDIUM / HIGH using config thresholds."""
    for level in ("low", "medium", "high"):
        lo, hi = config.DENSITY_THRESHOLDS.get(level, (0, 0))
        if lo <= vehicle_count < hi:
            return level.upper()
    return "HIGH"


# ─────────────────────────────────────────────────────────────────────────────
def run_full(args):
    input_mode, source, is_video_file = resolve_input_source(args)

    if input_mode == "sumo":
        import main_sumo
        log("Main", "INPUT_MODE='sumo' selected — launching SUMO simulation mode", "OK")
        sumo_args = argparse.Namespace(
            no_gui=args.no_gui,
            no_dashboard=args.no_dashboard,
        )
        main_sumo.run(sumo_args)
        return

    if is_video_file and not os.path.exists(source):
        log("Main", f"Video file not found: {source}", "ERR")
        log("Main", "Place your MP4 video inside 'videos/' (e.g. videos/indian_traffic.mp4) "
                    "or update VIDEO_SOURCE in config.py.", "INFO")
        sys.exit(1)

    loop_video = getattr(config, "LOOP_VIDEO", True) if args.loop is None else args.loop

    # ── Open video / webcam ─────────────────────────────────────────────────
    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        log("Main", f"Cannot open source: {source}", "ERR")
        sys.exit(1)

    if input_mode == "webcam":
        cap.set(cv2.CAP_PROP_FRAME_WIDTH,  config.FRAME_WIDTH)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)

    raw_fps = cap.get(cv2.CAP_PROP_FPS)
    if not raw_fps or math.isnan(raw_fps) or raw_fps <= 0 or raw_fps > 120:
        actual_fps = float(config.FPS_TARGET)
    else:
        actual_fps = float(raw_fps)

    total_video_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0) if is_video_file else 0
    src_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or config.FRAME_WIDTH)
    src_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or config.FRAME_HEIGHT)
    source_label = os.path.basename(str(source)) if is_video_file else f"Camera {source}"

    log("Main", f"Input mode: {input_mode.upper()} | Source: {source}", "OK")
    log("Main", f"Opened {src_w}x{src_h} @ {actual_fps:.1f} FPS"
                + (f" ({total_video_frames} frames, loop={loop_video})" if is_video_file else ""), "OK")

    # ── Initialise modules ───────────────────────────────────────────────────
    detector  = VehicleDetector()
    speed_est = SpeedEstimator(fps=actual_fps)
    zone_mgr  = ZoneManager()
    kpi_calc  = KPICalculator(list(config.LANE_ZONES.keys()))
    csv_exp   = CSVExporter()
    heatmap   = HeatmapOverlay((config.FRAME_HEIGHT, config.FRAME_WIDTH)) if args.heatmap else None

    # Signal controller (only in 'full' mode)
    signal_ctrl = None
    emerg_handler = None
    if args.mode == "full":
        signal_ctrl = SignalController(list(config.LANE_ZONES.keys()))
        signal_ctrl.start()
        emerg_handler = EmergencyHandler(zone_mgr, speed_est)
        log("Main", "Signal controller started", "OK")

    # ── Dashboard ────────────────────────────────────────────────────────────
    push_update = lambda d: None   # no-op default
    if not args.no_dashboard and args.mode != "analytics":
        from dashboard.app import run_dashboard, push_update as _push
        push_update = _push
        t = threading.Thread(target=run_dashboard, daemon=True)
        t.start()
        log("Main", f"Dashboard → http://localhost:{config.DASHBOARD_PORT}", "OK")

    # ── Logging helpers ──────────────────────────────────────────────────────
    frame_count   = 0
    loop_count    = 0
    seen_tracks   = set()
    fps_counter   = 0
    fps_time      = time.time()
    current_fps   = 0.0
    last_kpi_time = time.time()
    latest_kpis   = {}
    violations_today = 0
    last_violation_frame = -999
    violation_tid = None
    violation_spd = 0.0

    quit_hint = "Press Q to quit." if not args.no_display else "Press Ctrl+C to quit."
    log("Main", f"Processing started. {quit_hint}", "OK")
    log("Main", f"CSV → {csv_exp.summary_path}", "INFO")

    # ── Main loop ────────────────────────────────────────────────────────────
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                if is_video_file and loop_video:
                    loop_count += 1
                    log("Main", f"End of video reached — restarting (loop #{loop_count}).", "INFO")
                    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ret, frame = cap.read()
                    if not ret:
                        cap.release()
                        cap = cv2.VideoCapture(source)
                        ret, frame = cap.read()
                    if not ret:
                        log("Main", "Failed to restart video stream.", "ERR")
                        break
                    detector.reset_tracker()
                    speed_est.reset_crossings()
                else:
                    log("Main", "End of stream or read error.", "WARN")
                    break

            if frame.shape[1] != config.FRAME_WIDTH or frame.shape[0] != config.FRAME_HEIGHT:
                frame = cv2.resize(frame, (config.FRAME_WIDTH, config.FRAME_HEIGHT))

            frame_count += 1
            fps_counter += 1

            # ── Detection & Tracking ────────────────────────────────────────
            detections = detector.detect(frame)

            active_vehicles = len(detections)
            class_counts = {name: 0 for name in config.VEHICLE_CLASSES.values()}
            for d in detections:
                seen_tracks.add((loop_count, d.track_id))
                if d.class_name in class_counts:
                    class_counts[d.class_name] += 1
            total_unique = len(seen_tracks)
            density_level = classify_density(active_vehicles)

            # ── Speed Estimation ────────────────────────────────────────────
            speed_map = speed_est.update(detections)

            # ── Zone Occupancy ──────────────────────────────────────────────
            prev_counts = dict(zone_mgr.cumulative_counts)
            occupancy = zone_mgr.update(detections)
            for lane, new_total in zone_mgr.cumulative_counts.items():
                delta = new_total - prev_counts.get(lane, 0)
                if delta > 0:
                    kpi_calc.record(lane, delta)
            kpi_calc.record_speeds_bulk(speed_map, occupancy, zone_mgr)

            # ── Signal Adaptive Update ──────────────────────────────────────
            signal_states = {}
            green_times   = {}
            if signal_ctrl:
                signal_ctrl.update_density(occupancy)
                signal_states = signal_ctrl.get_states()
                green_times   = signal_ctrl.get_green_times()

                # Emergency preemption
                if emerg_handler:
                    emerg_lane = emerg_handler.check(detections)
                    if emerg_lane:
                        signal_ctrl.trigger_emergency(emerg_lane)

            # ── Speed violations ────────────────────────────────────────────
            for tid, spd in speed_map.items():
                if spd > config.SPEED_LIMIT_KMPH:
                    cls_name = next((d.class_name for d in detections if d.track_id == tid), "vehicle")
                    zone = next(iter(occupancy.keys()), "Unknown")
                    csv_exp.export_violation(tid, zone, spd, cls_name)
                    violations_today += 1
                    last_violation_frame = frame_count
                    violation_tid = tid
                    violation_spd = spd

            # ── KPI Snapshot ────────────────────────────────────────────────
            now = time.time()
            if now - last_kpi_time >= config.ANALYTICS_INTERVAL_SEC:
                last_kpi_time = now
                latest_kpis = kpi_calc.compute_snapshot(
                    zone_occupancy    = occupancy,
                    cumulative_counts = zone_mgr.cumulative_counts,
                    signal_green_times= green_times or {l: config.DEFAULT_GREEN
                                                        for l in config.LANE_ZONES},
                )
                csv_exp.export_snapshot(latest_kpis)

            # ── FPS ─────────────────────────────────────────────────────────
            if time.time() - fps_time >= 1.0:
                current_fps = fps_counter / (time.time() - fps_time)
                fps_counter = 0
                fps_time    = time.time()

            # ── Dashboard push ──────────────────────────────────────────────
            if frame_count == 1 or frame_count % 5 == 0:
                push_update({
                    "signal_states":    signal_states,
                    "green_times":      green_times,
                    "zone_occupancy":   occupancy,
                    "speed_map":        {str(k): v for k, v in speed_map.items()},
                    "latest_kpis":      latest_kpis,
                    "cumulative":       zone_mgr.cumulative_counts,
                    "fps":              round(current_fps, 1),
                    "frame_count":      frame_count,
                    "violations_today": violations_today,
                    "active_vehicles":  active_vehicles,
                    "total_vehicles":   total_unique,
                    "traffic_density":  density_level,
                    "class_counts":     class_counts,
                    "input_mode":       input_mode,
                    "source_name":      source_label,
                })

            # ── Draw ─────────────────────────────────────────────────────────
            if heatmap:
                heatmap.update(detections)
                frame = heatmap.render(frame)

            frame = zone_mgr.draw_zones(frame, signal_states)
            frame = detector.draw(frame, detections, speed_map)
            draw_speed_lines(frame)

            if signal_states:
                draw_signal_hud(frame, signal_states)

            draw_fps(frame, current_fps)
            draw_traffic_hud(
                frame,
                active_vehicles=active_vehicles,
                total_unique=total_unique,
                density_level=density_level,
                class_counts=class_counts,
                source_label=f"{input_mode.upper()}: {source_label}",
            )

            # Show speed violation alert for a few frames
            if frame_count - last_violation_frame < 60 and violation_tid is not None:
                draw_violation_alert(frame, violation_tid, violation_spd)

            if not args.no_display:
                cv2.imshow("SmartTrafficAI", frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    log("Main", "User quit.", "INFO")
                    break

            if args.max_frames is not None and frame_count >= args.max_frames:
                log("Main", f"Reached --max-frames={args.max_frames}. Stopping.", "INFO")
                break
    except KeyboardInterrupt:
        log("Main", "Stopped by user (Ctrl+C)", "WARN")

    # ── Cleanup ──────────────────────────────────────────────────────────────
    cap.release()
    if not args.no_display:
        cv2.destroyAllWindows()
    if signal_ctrl:
        signal_ctrl.stop()
    log("Main", f"Done. Processed {frame_count} frames. Reports saved to: {config.CSV_OUTPUT_DIR}", "OK")


# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    args = parse_args()

    if args.mode == "dashboard":
        from dashboard.app import run_dashboard
        log("Main", f"Dashboard only → http://localhost:{config.DASHBOARD_PORT}", "OK")
        run_dashboard()
    else:
        run_full(args)
