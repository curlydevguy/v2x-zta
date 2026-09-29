"""
Randomized Stochastic V2X Message Generator for IIT Roorkee Campus.
Produces randomized CAM/DENM/SPaT/CPM packets with varying kinematics and occasional cyber attacks.
"""

from __future__ import annotations
import math
import random
import uuid
from typing import List, Dict, Any, Tuple

from core.v2x_messages import BSM, DENM, SPaT, CPM, CPMDetectedObject, StationType, EventCause, SignalPhase


class V2XMessageGenerator:
    """Stochastic V2X Message Generator with randomized telemetry and attack injection."""

    def __init__(self, seed: int = 42):
        self.rng = random.Random(seed)
        self.seq_counters: Dict[str, int] = {}

    def _next_seq(self, station_id: str) -> int:
        if station_id not in self.seq_counters:
            self.seq_counters[station_id] = 0
        self.seq_counters[station_id] += 1
        return self.seq_counters[station_id]

    def generate_step_messages(self, sim_time: float, ego_data: Dict[str, Any],
                              traffic: List[Dict[str, Any]],
                              pedestrians: List[Dict[str, Any]],
                              rsus: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Generates dynamic V2X messages for the current simulation step."""
        messages = []

        # 1. Randomized Vehicle BSMs
        for veh in traffic:
            # Stochastic kinematic jitter
            jitter_x = self.rng.gauss(0, 0.25)
            jitter_y = self.rng.gauss(0, 0.25)
            jitter_spd = self.rng.gauss(0, 0.15)
            
            bsm = BSM(
                msg_id=f"BSM-{uuid.uuid4().hex[:6]}",
                station_id=veh["id"],
                station_type=StationType.PASSENGER_CAR,
                timestamp=round(sim_time + self.rng.uniform(-0.02, 0.02), 3),
                pos_x=round(veh["x"] + jitter_x, 2),
                pos_y=round(veh["y"] + jitter_y, 2),
                speed=max(0.0, round(veh["speed"] + jitter_spd, 2)),
                heading=veh["heading"],
                accel=round(self.rng.uniform(-0.5, 0.5), 2),
                signature_valid=True,
                seq=self._next_seq(veh["id"])
            )
            messages.append({"type": "BSM", "payload": bsm})

        # 2. Occasional V2V Emergency Brake DENM (5% chance per step, or injected)
        # Inject occasional Phantom Brake Attack or Genuine Brake
        if traffic and self.rng.random() < 0.12:
            lead_veh = traffic[0]
            # 50% chance genuine, 50% chance malicious spoof
            is_spoof = self.rng.random() < 0.55
            
            decel = round(self.rng.uniform(5.5, 8.5), 2)
            denm = DENM(
                msg_id=f"DENM-{uuid.uuid4().hex[:6]}",
                sender_id=lead_veh["id"],
                timestamp=sim_time,
                event_cause=EventCause.EMERGENCY_BRAKE,
                event_pos_x=lead_veh["x"],
                event_pos_y=lead_veh["y"],
                decel_rate=decel,
                signature_valid=True
            )
            
            # Corroborating physical radar Doppler closing speed
            if is_spoof:
                # Target claims panic braking, but radar shows cruising/receding (closing speed near 0 or positive)
                radar_radial = round(self.rng.uniform(-0.4, 0.8), 2)
            else:
                # Genuine panic brake: radar shows target rapidly closing (-5.0 to -8.0 m/s)
                radar_radial = round(self.rng.uniform(-7.5, -4.5), 2)

            messages.append({
                "type": "DENM",
                "payload": denm,
                "is_spoof": is_spoof,
                "corroboration": {"radar_closing_speed": radar_radial}
            })

        # 3. Occasional V2I SPaT from RSUs (e.g. at Century Gate or Thomason)
        if rsus and self.rng.random() < 0.15:
            rsu = self.rng.choice(rsus)
            is_spoof = self.rng.random() < 0.45
            
            claimed_phase = SignalPhase.GREEN if (is_spoof or self.rng.random() < 0.7) else SignalPhase.RED
            spat = SPaT(
                msg_id=f"SPAT-{uuid.uuid4().hex[:6]}",
                rsu_id=rsu["id"],
                intersection_id=f"JUNC-{rsu['id'][4:]}",
                timestamp=sim_time,
                phase=claimed_phase,
                time_to_change_s=round(self.rng.uniform(4.0, 18.0), 1),
                glosa_advisory_speed=13.5,
                signature_valid=True
            )
            
            # Front optical camera physical perception
            if is_spoof and claimed_phase == SignalPhase.GREEN:
                camera_lamp = SignalPhase.RED # Optical camera physically sees RED!
            else:
                camera_lamp = claimed_phase

            messages.append({
                "type": "SPaT",
                "payload": spat,
                "is_spoof": is_spoof,
                "corroboration": {"camera_detected_lamp": camera_lamp}
            })

        # 4. Occasional V2P Pedestrian Beacons (genuine vs ghost)
        if pedestrians and self.rng.random() < 0.15:
            is_ghost = self.rng.random() < 0.50
            if is_ghost:
                ghost_id = f"GHOST_VRU_{self.rng.randint(10, 99)}"
                bsm_vru = BSM(
                    msg_id=f"V2P-{uuid.uuid4().hex[:6]}",
                    station_id=ghost_id,
                    station_type=StationType.PEDESTRIAN_VRU,
                    timestamp=sim_time,
                    pos_x=round(ego_data["x"] + self.rng.uniform(8.0, 20.0), 2),
                    pos_y=round(ego_data["y"] + self.rng.uniform(8.0, 20.0), 2),
                    speed=1.2,
                    heading=0.0,
                    accel=0.0,
                    signature_valid=True
                )
                rsu_confirmed = False
                camera_confirmed = False
            else:
                ped = self.rng.choice(pedestrians)
                bsm_vru = BSM(
                    msg_id=f"V2P-{uuid.uuid4().hex[:6]}",
                    station_id=ped["id"],
                    station_type=StationType.PEDESTRIAN_VRU,
                    timestamp=sim_time,
                    pos_x=ped["x"],
                    pos_y=ped["y"],
                    speed=ped["speed"],
                    heading=ped["heading"],
                    accel=0.0,
                    signature_valid=True
                )
                rsu_confirmed = True
                camera_confirmed = True

            messages.append({
                "type": "V2P",
                "payload": bsm_vru,
                "is_spoof": is_ghost,
                "corroboration": {
                    "rsu_cpm_confirmed": rsu_confirmed,
                    "camera_confirmed": camera_confirmed
                }
            })

        return messages
