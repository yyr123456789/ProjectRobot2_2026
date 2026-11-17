"""Command line interface: demo, run, enrol, inspect."""

from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
import time
from pathlib import Path

from . import display
from .config import PROJECT_ROOT, Settings
from .enrollment import capture_samples, enrol, train_from_vault
from .reporting import annotate_frame, compose_evidence, save
from .robot import Link, RobotSession
from .security import Vault
from .transport import open_transport
from .vision.camera import open_camera
from .vision.detector import build_detector
from .vision.features import describe
from .vision.simulator import SimulatedCamera
from .voting import VoteBuffer

DEMO_NAMES = ["Alice Chen", "Ben Okafor", "Chloe Martin"]
DEMO_DIGITS = {"Alice Chen": "1", "Ben Okafor": "2", "Chloe Martin": "3"}
# (subject, frames) - None is a stranger, i.e. someone who never enrolled
DEMO_SCRIPT: list[tuple[str | None, int]] = [
    ("Alice Chen", 6),
    ("Ben Okafor", 4),
    (None, 3),
    ("Chloe Martin", 4),
    (None, 2),
    ("Alice Chen", 3),
]


class FakeClock:
    """Deterministic time so the demo output is reproducible."""

    def __init__(self, step: float = 0.4):
        self.now = 1000.0
        self.step = step

    def __call__(self) -> float:
        self.now += self.step
        return self.now


def build_demo_vault(settings: Settings, path: Path, samples: int = 8) -> tuple[Vault, object]:
    if path.exists():
        path.unlink()
    vault = Vault(path, settings.passphrase).load()
    camera = SimulatedCamera(DEMO_NAMES, seed=11)
    for index, name in enumerate(DEMO_NAMES):
        camera.set_subject(name)
        frames = capture_samples(camera, count=samples)
        enrol(vault, name, frames, digit=index + 1)
    return vault, train_from_vault(vault, threshold=settings.threshold)


def demo(args: argparse.Namespace) -> int:
    settings = Settings.load()
    settings.threshold = args.threshold or settings.threshold

    data_dir = PROJECT_ROOT / "data"
    data_dir.mkdir(exist_ok=True)
    vault, recogniser = build_demo_vault(settings, data_dir / "demo_vault.json")

    print("FaceGate demo - offline simulation of the micro:bit robot")
    print("=" * 78)
    print(f"vault      : data/demo_vault.json ({len(vault.records)} identities)")
    print(f"recogniser : {recogniser.name}  threshold={settings.threshold:.2f}")
    print()
    print("Enrolled identities (only hashes are stored, never images):")
    print(f"  {'id':>2}  {'name':<14} {'digit':>5}  {'samples':>7}  face hash (first 32 hex)")
    for record in vault.records:
        print(f"  {record.sid:>2}  {record.name:<14} {record.digit:>5}  {record.samples:>7}  {record.face_hash[:32]}")
    print()

    transport = open_transport("mock" if not args.port else "serial", args.port)
    link = Link(transport)
    clock = FakeClock(step=0.4)
    session = RobotSession(
        link,
        digits=DEMO_DIGITS,
        cooldown=settings.cooldown_seconds,
        hold=settings.hold_seconds,
        clock=clock,
    )
    session.start()

    detector = build_detector("centre")
    camera = SimulatedCamera(DEMO_NAMES, seed=23)
    vote = VoteBuffer(window=5, min_votes=3)
    evidence = PROJECT_ROOT / "docs" / "figures"
    evidence.mkdir(parents=True, exist_ok=True)

    print(f"{'#':>3}  {'truth':<13} {'raw':<13} {'score':>6}  {'run':>5}  {'decision':<10} {'LED':<6}")
    print("-" * 86)
    rows = []
    frame_no = 0
    saved: set[str] = set()
    for subject, count in DEMO_SCRIPT:
        camera.set_subject(subject)
        for _ in range(count):
            frame_no += 1
            frame, truth = camera.read()
            boxes = detector.detect(frame)
            if not boxes:
                session.on_frame(False)
                rows.append((frame_no, truth or "stranger", "-", 0.0, "0/5", "no-face", "blank"))
                continue
            descriptor = describe(boxes[0].crop(frame))
            prediction = recogniser.predict(descriptor)
            ballot = vote.push(prediction)
            session.on_frame(True)
            decision = session.on_prediction(ballot.label, ballot.score, ballot.known)
            session.tick()
            truth_label = truth or "stranger"
            votes = f"{ballot.votes}/{ballot.window}"
            rows.append((frame_no, truth_label, ballot.label, ballot.score, votes, decision.action, display_key(decision)))
            print(
                f"{frame_no:>3}  {truth_label:<13} {prediction.label:<13} "
                f"{prediction.score:>6.3f}  {votes:>5}  {decision.action:<10} {display_key(decision):<6}"
            )
            wanted = (decision.action == "grant" and truth) or (decision.action == "deny" and not truth)
            kind = "grant" if decision.action == "grant" else "deny"
            if args.evidence and wanted and kind not in saved:
                saved.add(kind)
                caption = (
                    f"Frame {frame_no} - {'enrolled user' if truth else 'unseen face'}"
                    f" - score {ballot.score:.2f}"
                )
                panel = annotate_frame(
                    frame,
                    boxes[0],
                    ballot.label if ballot.known else "unknown",
                    f"{ballot.score:.2f}",
                    accent=(90, 220, 140) if decision.action == "grant" else (240, 120, 90),
                )
                evidence_img = compose_evidence(panel, display_key(decision), caption)
                name = "fig_live_grant.png" if decision.action == "grant" else "fig_live_deny.png"
                save(evidence_img, evidence / name)
                print(f"    saved {evidence / name}".replace(str(PROJECT_ROOT), "."))

    print("-" * 86)
    print(
        f"frames={session.stats['frames']}  faces={session.stats['faces']}  "
        f"matched={session.stats['matched']}  unknown={session.stats['unknown']}  "
        f"suppressed={session.stats['rejected']}"
    )
    print(f"transport: {transport.name}  frames sent: {transport.state['frames']}  "
          f"display now: {transport.state['display']}  motors: {transport.state['motion']}")
    print()

    grants = [r for r in rows if r[5] == "grant"]
    denies = [r for r in rows if r[5] == "deny"]
    wrong = sum(1 for r in grants if r[1] == "stranger")
    print(f"access decisions: {len(grants)} grant(s), {len(denies)} deny(ies), "
          f"{len(grants) - wrong}/{len(grants)} correct "
          f"({0.0 if not grants else 100.0 * (len(grants) - wrong) / len(grants):.1f}% precision)")

    if args.json:
        payload = {
            "rows": rows,
            "stats": session.stats,
            "grants": len(grants),
            "denies": len(denies),
            "wrong_grants": wrong,
            "threshold": settings.threshold,
        }
        Path(args.json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json).write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"wrote {args.json}")
    session.close()
    return 0


def display_key(decision) -> str:
    if decision is None:
        return "blank"
    return decision.digit if decision.known else display.DENIED


def run(args: argparse.Namespace) -> int:
    """Live loop: camera -> recognition -> robot, with a CSV log."""
    settings = Settings.load()
    vault = Vault(settings.path(settings.vault_path), settings.passphrase).load()
    if not vault.records:
        print("no identities enrolled; run: python -m facegate enroll <name>")
        return 2
    recogniser = train_from_vault(vault, threshold=settings.threshold)
    detector = build_detector(settings.detector)
    camera = open_camera(settings.camera_mode, settings.camera_index, [r.name for r in vault.records])
    transport = open_transport(
        "mock" if settings.camera_mode == "sim" else settings.transport,
        settings.serial_port or args.port,
    )
    digits = {r.name: str(r.digit) for r in vault.records}
    session = RobotSession(Link(transport), digits=digits, cooldown=settings.cooldown_seconds,
                           hold=settings.hold_seconds, drive_burst=settings.drive_burst_seconds)
    session.start()

    log_path = settings.path(settings.log_csv)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_file = log_path.open("a", newline="", encoding="utf-8")
    writer = csv.writer(log_file)
    if log_file.tell() == 0:
        writer.writerow(["timestamp", "label", "score", "known", "action"])

    print(f"[{camera.name}] running, {len(vault.records)} identities, Ctrl+C to stop")
    vote = VoteBuffer(window=5, min_votes=3)
    started = time.time()
    try:
        while args.duration <= 0 or time.time() - started < args.duration:
            frame, _ = camera.read()
            if frame is None:
                time.sleep(0.05)
                continue
            boxes = detector.detect(frame)
            if not boxes:
                session.on_frame(False)
                session.tick()
                vote.reset()
                continue
            prediction = recogniser.predict(describe(boxes[0].crop(frame)))
            ballot = vote.push(prediction)
            decision = session.on_prediction(ballot.label, ballot.score, ballot.known)
            session.tick()
            writer.writerow([time.strftime("%Y-%m-%dT%H:%M:%S"), ballot.label,
                             f"{ballot.score:.3f}", int(ballot.known), decision.action])
            log_file.flush()
            if decision.action == "grant":
                print(f"  GRANT  {ballot.label:<14} digit={decision.digit}  score={ballot.score:.3f}  "
                      f"votes={ballot.votes}/{ballot.window}")
            elif decision.action == "deny":
                print(f"  DENY   unknown        score={ballot.score:.3f}")
            if args.show:
                print(f"    display={transport.state.get('display')} motors={transport.state.get('motion')}")
    except KeyboardInterrupt:
        print("stopped")
    finally:
        session.close()
        camera.release()
        transport.close()
        log_file.close()
    return 0


def enroll(args: argparse.Namespace) -> int:
    settings = Settings.load()
    vault = Vault(settings.path(settings.vault_path), settings.passphrase).load()
    camera = open_camera(args.mode or settings.camera_mode, settings.camera_index, [args.name])
    camera.set_subject(args.name) if isinstance(camera, SimulatedCamera) else None
    print(f"capturing {args.samples} frames for {args.name} ...")
    samples = capture_samples(camera, count=args.samples)
    result = enrol(vault, args.name, samples, digit=args.digit)
    camera.release() if hasattr(camera, "release") else None
    print(f"enrolled {result.name}: {result.samples} frames, "
          f"digit {result.descriptor.shape[0]}-d template, hash {result.face_hash[:32]}...")
    return 0


def inspect(args: argparse.Namespace) -> int:
    settings = Settings.load()
    vault = Vault(settings.path(args.vault or settings.vault_path), settings.passphrase).load()
    print(f"{len(vault.records)} identities in {vault.path}")
    for record in vault.records:
        print(f"  {record.sid:>2}  {record.name:<16} digit {record.digit}  "
              f"samples {record.samples:>2}  created {record.created}")
        print(f"      hash  {record.face_hash}")
        print(f"      salt  {record.salt}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="facegate", description="FaceGate: micro:bit face-recognition robot")
    sub = parser.add_subparsers(dest="command", required=True)

    p_demo = sub.add_parser("demo", help="run the deterministic offline demonstration")
    p_demo.add_argument("--threshold", type=float, default=None)
    p_demo.add_argument("--json", default="")
    p_demo.add_argument("--evidence", action="store_true", help="write annotated frames to docs/figures")
    p_demo.add_argument("--port", default="")
    p_demo.set_defaults(func=demo)

    p_run = sub.add_parser("run", help="live loop against camera and robot")
    p_run.add_argument("--duration", type=float, default=0)
    p_run.add_argument("--port", default="")
    p_run.add_argument("--show", action="store_true")
    p_run.set_defaults(func=run)

    p_enroll = sub.add_parser("enroll", help="enrol one person")
    p_enroll.add_argument("name")
    p_enroll.add_argument("--samples", type=int, default=12)
    p_enroll.add_argument("--digit", type=int, default=None)
    p_enroll.add_argument("--mode", default="")
    p_enroll.set_defaults(func=enroll)

    p_inspect = sub.add_parser("inspect", help="show the vault without decrypting templates")
    p_inspect.add_argument("--vault", default="")
    p_inspect.set_defaults(func=inspect)

    args = parser.parse_args(argv)
    return int(args.func(args) or 0)


if __name__ == "__main__":
    sys.exit(main())
