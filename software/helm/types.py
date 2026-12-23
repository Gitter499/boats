"""Shared contracts for the autonomy stack. Every module talks through these types.

Frames and units (used everywhere, no exceptions):
  local frame : x = North [m], y = East [m] from the course origin; psi = heading, clockwise from North [rad]
  body frame  : u = surge fwd [m/s], v = sway to starboard [m/s], r = yaw rate clockwise [rad/s]
  bearing     : relative to bow, positive to starboard [rad]
  time        : seconds, monotonic, from Clock.now(); never call time.time() in logic
"""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Optional, Protocol, Sequence


class Color(str, Enum):
    UNKNOWN = 'unknown'; RED = 'red'; GREEN = 'green'; BLUE = 'blue'
    YELLOW = 'yellow'; BLACK = 'black'; ORANGE = 'orange'


class Kind(str, Enum):
    """What a detection or landmark is."""
    UNKNOWN = 'unknown'
    BUOY = 'buoy'            # ball buoy (gate/obstacle/target); color says which
    BEACON = 'beacon'        # lit indicator on a buoy or dock slip
    VESSEL = 'vessel'        # coroplast delivery boat; shape says which
    DOCK = 'dock'            # dock structure / slip opening
    LIGHT = 'light'          # fire / window light panel in a docking bay


class Shape(str, Enum):
    NONE = 'none'; CRUCIFORM = 'cruciform'; CIRCLE = 'circle'; SQUARE = 'square'; TRIANGLE = 'triangle'


class Light(str, Enum):
    """Beacon state. Superset of RobotX 2026 BeaconState so either season's rules map onto it."""
    UNKNOWN = 'unknown'; OFF = 'off'; STEADY = 'steady'; FLASHING = 'flashing'


class Mode(str, Enum):
    KILLED = 'killed'; MANUAL = 'manual'; AUTO = 'auto'


@dataclass
class NavState:
    t: float
    x: float; y: float; psi: float
    u: float = 0.0; v: float = 0.0; r: float = 0.0
    lat: float = 0.0; lon: float = 0.0
    mode: Mode = Mode.AUTO
    nav_ok: bool = True           # False when position/heading is stale or EKF is unhealthy
    battery_v: float = 0.0


@dataclass
class Detection:
    """One object seen in one camera frame (already projected to bearing/range)."""
    t: float
    kind: Kind
    bearing: float
    range: float
    color: Color = Color.UNKNOWN
    shape: Shape = Shape.NONE
    light: Light = Light.UNKNOWN
    conf: float = 1.0
    range_sigma: float = 0.5
    bearing_sigma: float = 0.02
    slip: Optional[int] = None    # slip number if read from the dock banner
    bbox: Optional[tuple] = None


@dataclass
class Landmark:
    id: int
    kind: Kind
    x: float; y: float
    sigma: float
    color: Color = Color.UNKNOWN
    shape: Shape = Shape.NONE
    light: Light = Light.UNKNOWN
    slip: Optional[int] = None
    hits: int = 0
    t_first: float = 0.0
    t_last: float = 0.0
    radius: float = 0.2           # physical radius for obstacle avoidance
    sequence: Optional[tuple] = None   # decoded two-colour flash (first, second) for marina window lights


@dataclass
class Command:
    """Normalised body-axis effort in [-1, 1]. The allocator turns it into thruster outputs."""
    surge: float = 0.0
    sway: float = 0.0
    yaw: float = 0.0


@dataclass
class PayloadCommand:
    pump: bool = False
    nozzle_pan: float = 0.0       # rad, relative to bow, + to starboard
    drop_ball: bool = False       # rising edge opens the gate of the ball ramp for one ball


class TaskId(str, Enum):
    """RoboBoat 2027 primer task numbering."""
    NONE = 'none'
    SAFE_PASSAGE = 'safe_passage'          # 1
    SPRINT = 'sprint'                      # 2
    MARINA = 'marina'                      # 3
    DELIVERY = 'delivery'                  # 4
    DYNAMIC_RESPONSE = 'dynamic_response'  # 5


class Tier(str, Enum):
    CORE = 'core'; ADVANCED = 'advanced'; DISRUPTIVE = 'disruptive'


class Status(str, Enum):
    RUNNING = 'running'; DONE = 'done'; FAILED = 'failed'


@dataclass
class Tasking:
    """An instruction pushed by RoboCommand. kind: 'deliver_water' | 'deliver_ball' | 'rally' | 'keep_out' |
    'all_clear' | 'run_start'. Coordinates are lat/lon as received; comms converts to local x/y."""
    seq: int
    kind: str
    t: float
    x: Optional[float] = None
    y: Optional[float] = None
    radius: float = 5.0
    shapes: Sequence[Shape] = ()
    raw: Any = None


@dataclass
class Report:
    """Outbound report, protocol neutral. kind: 'heartbeat' | 'object' | 'passage' | 'gate' | 'delivery' |
    'docking' | 'fire' | 'ack' | 'ready'. Backends in helm.comms map it to the season's protobuf."""
    kind: str
    t: float
    fields: dict = field(default_factory=dict)


class Clock(Protocol):
    def now(self) -> float: ...


class Vehicle(Protocol):
    """Implemented by sim.vehicle.SimVehicle and helm.drivers.mavlink.MavlinkVehicle."""
    def state(self) -> NavState: ...
    def command(self, cmd: Command) -> None: ...
    def payload(self, cmd: PayloadCommand) -> None: ...


class Detector(Protocol):
    """Implemented by helm.perception.CameraDetector and sim.sensors.SimDetector."""
    def poll(self) -> Sequence[Detection]: ...


class RoboCommandLink(Protocol):
    def send(self, report: Report) -> None: ...
    def poll(self) -> Sequence[Tasking]: ...


@dataclass
class Context:
    """Everything a behaviour may read. Behaviours must not touch drivers directly."""
    t: float
    dt: float
    nav: NavState
    landmarks: Sequence[Landmark]
    cfg: dict
    report: Callable[[Report], None]
    pinger_bearing: Optional[float] = None     # rad relative to bow, None if not heard
    pinger_snr: float = 0.0
    obstacles: Sequence[Landmark] = ()
    detections: Sequence[Detection] = ()       # raw detections of this step, e.g. to learn from where a sail was readable
    t_frame: Optional[float] = None            # capture time of the newest camera frame, also when it showed nothing; None if unknown


class Behavior(Protocol):
    """A task. step() is called at cfg['rate_hz']; returns motion + payload commands and status."""
    task: TaskId
    def step(self, ctx: Context) -> tuple[Command, PayloadCommand, Status]: ...
    def reset(self) -> None: ...
