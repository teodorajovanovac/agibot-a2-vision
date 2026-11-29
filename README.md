# BallNet · AGIBOT A2 Table Tennis Vision

BallNet tracks a table tennis ball frame by frame. This package brings together a local web demo, two sets of model weights, video and A2 camera processing, rally event logic, training tools, and tests from the hackathon project.

## Run the demo

From the repository root, run these commands in PowerShell with Python 3.11 installed.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe server.py
```

Open the local demo, choose an MP4 or WebM file your browser can play, and click **Prati lopticu** (Track the ball). The orange line shows the recent trajectory. A green circle marks a detection and a yellow circle marks a short-term prediction. Use **loptica tamnija od pozadine** (ball darker than the background) when the ball moves in front of a bright light source. The demo processes the video locally. [Open the local demo](http://127.0.0.1:8000)

For a quick test, select the three-second synthetic clip from the `demo/` folder. The ball briefly disappears partway through. [Synthetic test clip](demo/synthetic-ball.webm)

![Web demo showing a detected ball and its trajectory](demo/dashboard.png)

The demo uses `ballnet_robot.onnx` by default. To use the NumPy model, run `python server.py --ballnet models/ballnet/ballnet_robot.npz`. To use a different port, add for example `--port 8080`.

## From frames to a trajectory

```mermaid
flowchart LR
    A["Video frame"] --> B["OpenCV: candidates from frame differences"]
    B --> C["BallNet: score each 32 × 32 patch"]
    C --> D["MHT: link detections over time"]
    D --> E["Ball coordinates and observation type"]
    E --> F["Web demo: overlay the trajectory"]
    E --> G["A2: table calibration and rally analysis"]
```

1. OpenCV compares the current frame with the previous two to find small regions where pixel intensity changed. It processes frames at up to 960 pixels wide and can align earlier frames to compensate for camera motion. [Candidate detection](table_tennis/vision/candidates.py)
2. BallNet scores each 32 × 32 patch. Three input channels hold the BGR color values and the fourth holds the frame difference. The three convolutional blocks feed a classifier that produces one score per candidate. [BallNet inference](table_tennis/vision/ballnet.py)
3. Multiple hypothesis tracking (MHT) considers several possible trajectories and links detections based on motion over time. Its output is `observed` when it detects the ball, `predicted` when a confirmed track bridges a short gap, or `missing` when the track is lost. Coordinates are in the original video's pixel space. [Tracker](table_tennis/vision/mht.py)
4. On A2, the operator calibrates the four table corners and the net. The system uses the trajectory to estimate bounces and propose a rally outcome. The match backend records the point after confirmation. [Rally logic](table_tennis/vision/point_logic.py)

## Model weights and training

| Weights | Origin | Formats |
| --- | --- | --- |
| `ballnet` / `net_final.pt` | Hackathon baseline trained on labeled candidates from a single phone recording | ONNX, NPZ, and PyTorch checkpoint |
| `ballnet_robot` | Variant from the locally saved web demo and its accompanying project copy | ONNX, NPZ, and PyTorch checkpoint |

ONNX inference uses OpenCV DNN. NPZ inference runs in NumPy. Training and export require PyTorch and ONNX, plus the original footage to reproduce training. The training notes cover frame preparation, labeling, evaluation, and export. [Training notes](training/ballnet/README.md) · [Network architecture](training/ballnet/net.py) · [Fine-tuning on robot footage](training/ballnet/robot_clip.py)

For the baseline model, the team reported detecting the ball in flight in 88–96% of the relevant frames across evaluation segments from a single phone recording. Evaluating another camera requires separately labeled footage. The demo reports detection and prediction counts, which can be compared with manual labels to measure accuracy.

## Process a video from the command line

```powershell
.\.venv\Scripts\python.exe check.py "clip.mp4"
.\.venv\Scripts\python.exe -m table_tennis.vision.run_video "clip.mp4" --config demo.config.yaml --ballnet models/ballnet/ballnet_robot.onnx --csv trajectory.csv --overlay result.mp4
```

`check.py` verifies that the video decodes and that the model produces at least one detection. To run the tests for simulated camera input, calibration, tracking, and point proposals, install `pytest` and run `python -m pytest -q tests/table_tennis/vision`.

## Source and robot integration

The web demo comes from the local `ballnet_web` project. The A2 camera code, video and rally processing, baseline weights, and tests come from the team project **AGIBOT A2 Hackathon**. The extracted package retains the original module names and structure. [Source commit](https://github.com/VukasinLukic/agibot-a2-Hackathon/tree/afb7a1f95ee0a468a2fff44e4519d91a6624c0ae)

Live mode requires the A2 ROS 2 camera feed, calibration for the table's position, and the match backend from the original project. The team's technical notes cover startup commands, the command protocol, and the verification steps. [Vision module](https://github.com/VukasinLukic/agibot-a2-Hackathon/blob/afb7a1f95ee0a468a2fff44e4519d91a6624c0ae/table_tennis/vision/README.md) · [A2 integration](https://github.com/VukasinLukic/agibot-a2-Hackathon/blob/afb7a1f95ee0a468a2fff44e4519d91a6624c0ae/docs/ROBOT_VISION_KIT.md)
