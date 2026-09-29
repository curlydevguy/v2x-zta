"""
V2X Protocol & Telemetry Message Definitions.
Complies with SAE J2735 / ETSI EN 302 637-2 (CAM), EN 302 637-3 (DENM), and ETSI TR 103 562 (CPM).
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


class StationType(str, Enum):
    PASSENGER_CAR = "PASSENGER_CAR"
    EMERGENCY_VEHICLE = "EMERGENCY_VEHICLE"
    PEDESTRIAN_VRU = "PEDESTRIAN_VRU"
    RSU = "ROADSIDE_UNIT"


class SignalPhase(str, Enum):
    RED = "RED"
    YELLOW = "YELLOW"
    GREEN = "GREEN"


class EventCause(str, Enum):
    EMERGENCY_BRAKE = "EMERGENCY_ELECTRONIC_BRAKE_LIGHT"
    ROAD_HAZARD = "STATIONARY_HAZARD"
    CROSSWALK_PEDESTRIAN = "V2P_PEDESTRIAN_CROSSING"
    SPEED_ADVISORY = "GLOSA_GREEN_WAVE"


@dataclass
class BSM:
    """Basic Safety Message / Cooperative Awareness Message (CAM)."""
    msg_id: str
    station_id: str
    station_type: StationType
    timestamp: float
    pos_x: float
    pos_y: float
    speed: float
    heading: float
    accel: float
    signature_valid: bool = True
    seq: int = 0


@dataclass
class DENM:
    """Decentralized Environmental Notification Message."""
    msg_id: str
    sender_id: str
    timestamp: float
    event_cause: EventCause
    event_pos_x: float
    event_pos_y: float
    decel_rate: float
    signature_valid: bool = True


@dataclass
class SPaT:
    """Signal Phase and Timing Broadcast from RSU."""
    msg_id: str
    rsu_id: str
    intersection_id: str
    timestamp: float
    phase: SignalPhase
    time_to_change_s: float
    glosa_advisory_speed: float
    signature_valid: bool = True


@dataclass
class CPMDetectedObject:
    object_id: str
    pos_x: float
    pos_y: float
    speed: float
    confidence: float


@dataclass
class CPM:
    """Collective Perception Message Broadcast from Elevated RSU."""
    msg_id: str
    rsu_id: str
    timestamp: float
    detected_objects: List[CPMDetectedObject] = field(default_factory=list)
