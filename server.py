"""Web dashboard: upload video -> BallNet lanac (kandidati -> BallNet -> MHT) -> putanja loptice.

    python server.py [--port 8000] [--ballnet models/ballnet/ballnet_robot.onnx]

Odgovor je NDJSON: {"progress"} linije, pa {"done", "points"}. Stranica pusta
original i crta tacke preko njega po vremenu kadra.
"""
from __future__ import annotations

import argparse
import json
import os
import tempfile
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import cv2
import numpy as np

from table_tennis.vision.ballnet import load_ballnet
from table_tennis.vision.candidates import CandidateParams
from table_tennis.vision.config import load_config
from table_tennis.vision.frame import ORIGIN_FILE, Frame
from table_tennis.vision.mht import TrackerParams
from table_tennis.vision.pipeline import BallNetPipeline

HERE = Path(__file__).resolve().parent
CONFIG = load_config(HERE / "demo.config.yaml")
DEFAULT_WEIGHTS = HERE / "models" / "ballnet" / "ballnet_robot.onnx"


def track(path: str, net, darker: bool = False):
    """Yield ("progress", done, total) and finally ("done", points, meta). Same params as BallTracker."""
    params = TrackerParams()
    pipe = BallNetPipeline(
        net,
        work_width=CONFIG.work_width_px,
        compensate=CONFIG.compensate_motion,
        tracker_params=replace(params, coast=min(params.coast, CONFIG.missing_frames - 1)),
        candidate_params=CandidateParams(compensate=CONFIG.compensate_motion, darker=darker),
    )
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise ValueError("OpenCV ne moze da otvori video")
    total = max(0, int(cap.get(cv2.CAP_PROP_FRAME_COUNT)))  # webm vraca smece
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    points, seq, last_t = [], 0, -1.0
    while True:
        ok, image = cap.read()
        if not ok:
            break
        # POS_MSEC prati pravo vreme kadra (webm/VFR); fallback na seq/fps.
        t = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0
        if t <= last_t:
            t = seq / fps
        last_t = t
        h, w = image.shape[:2]
        seq += 1
        hit = pipe.step(Frame(seq, int(t * 1e9), w, h, np.ascontiguousarray(image), "upload", ORIGIN_FILE))
        if hit is not None:
            points.append({"t": round(t, 4), "x": round(hit.x, 1), "y": round(hit.y, 1),
                           "kind": hit.kind, "p": round(float(hit.prob), 3)})
        if seq % 15 == 0:
            yield "progress", seq, total
    cap.release()
    observed = sum(p["kind"] == "observed" for p in points)
    yield "done", points, {"frames": seq, "width": w if seq else 0, "height": h if seq else 0,
                           "fps": fps, "observed": observed, "predicted": len(points) - observed}


class Handler(BaseHTTPRequestHandler):
    net = None

    def do_GET(self):
        if self.path not in ("/", "/index.html"):
            return self.send_error(404)
        body = (HERE / "index.html").read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        url = urlsplit(self.path)
        if url.path != "/track":
            return self.send_error(404)
        try:
            size = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return self.send_error(400, "neispravna velicina fajla")
        if not 0 < size <= 1 << 30:
            return self.send_error(400, "prazan ili prevelik fajl")
        fd, tmp = tempfile.mkstemp(suffix=".video")
        try:
            with os.fdopen(fd, "wb") as out:
                left = size
                while left:
                    chunk = self.rfile.read(min(left, 1 << 20))
                    if not chunk:
                        return self.send_error(400, "nepotpun video")
                    out.write(chunk)
                    left -= len(chunk)
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson")
            self.end_headers()
            send = lambda obj: (self.wfile.write((json.dumps(obj) + "\n").encode()), self.wfile.flush())
            try:
                darker = parse_qs(url.query).get("darker") == ["1"]
                for kind, a, b in track(tmp, self.net, darker=darker):
                    send({"progress": a, "total": b} if kind == "progress" else {"done": True, "points": a, **b})
            except Exception as exc:  # posalji gresku stranici umesto prekinute veze
                send({"error": str(exc)})
        finally:
            os.unlink(tmp)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--ballnet", type=Path, default=DEFAULT_WEIGHTS)
    args = ap.parse_args()
    Handler.net = load_ballnet(args.ballnet)
    # ponytail: jedan zahtev u isto vreme (deljen net); ThreadingHTTPServer + net po zahtevu ako treba paralelno
    server = HTTPServer(("127.0.0.1", args.port), Handler)
    print(f"BallNet dashboard: http://127.0.0.1:{args.port}  (tezine: {Path(args.ballnet).name})", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
