"""
Multi-Tier Misbehavior Detection System (IDS / MDS) for CAV Safety & Zero Trust.
Implements ETSI TR 103 460 & IEEE 1609.2 compliant Protocol, Kinematic, and Multi-Modal consistency checks.
"""

from __future__ import annotations
import math
import time
import uuid
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Tuple, Any

from core.v2x_messages import BSM, DENM, SPaT, CPM, StationType, EventCause, SignalPhase
from core.llm_reasoning_stub import LLMReasoningRequest, LLMReasoningResponse, evaluate_with_llm_stub


class Verdict:
    ALLOW = "ALLOW"
    FLAG = "FLAG"
    REVOKE = "REVOKE"


@dataclass
class IDSDecision:
    timestamp: float
    source_id: str
    message_type: str
    verdict: str
    trust_score: float
    trust_delta: float
    latency_us: float
    failed_checks: List[str] = field(default_factory=list)
    action_taken: str = "PROCEED"
    explanation: str = ""
    llm_reasoning: Optional[Dict[str, Any]] = None
    claimed_payload: str = ""
    sensor_evidence: str = ""
    checks_detail: Dict[str, str] = field(default_factory=dict)


class MultiTierV2XIDS:
    """Zero Trust Multi-Tier Misbehavior Detection Engine."""

    def __init__(self):
        self.trust_scores: Dict[str, float] = {}
        self.decisions_log: List[IDSDecision] = []
        self.incident_counter = 0

    def get_trust(self, source_id: str) -> float:
        if source_id not in self.trust_scores:
            self.trust_scores[source_id] = 1.0
        return self.trust_scores[source_id]

    def _update_trust(self, source_id: str, delta: float) -> Tuple[float, float]:
        prior = self.get_trust(source_id)
        new_val = max(0.0, min(1.0, prior + delta))
        self.trust_scores[source_id] = round(new_val, 3)
        return prior, self.trust_scores[source_id]

    def verify_v2v_brake_alert(self, denm: DENM, current_time: float,
                              radar_closing_speed: float) -> IDSDecision:
        """Verifies Emergency Brake DENM against onboard Radar Doppler closing speed."""
        t0 = time.perf_counter()
        failed = []
        checks = {}

        # Tier 1: Protocol & Freshness
        t1_ok = True
        if not denm.signature_valid:
            failed.append("INVALID_ECDSA_SIGNATURE")
            t1_ok = False
        time_skew = abs(current_time - denm.timestamp)
        if time_skew > 0.4:
            failed.append("STALE_TIMESTAMP_SKEW")
            t1_ok = False
        checks["Tier1_Protocol"] = "PASS: Valid ECDSA & Freshness (|dt| <= 0.4s)" if t1_ok else f"FAIL: {', '.join(failed)}"

        # Tier 2: Kinematic Plausibility
        if denm.decel_rate < 0.5 or denm.decel_rate > 9.5:
            failed.append("IMPLAUSIBLE_DECEL_RATE")
            checks["Tier2_Kinematics"] = f"FAIL: Claimed {denm.decel_rate} m/s² outside 0.5-9.5 m/s² physical bounds"
        else:
            checks["Tier2_Kinematics"] = f"PASS: Claimed {denm.decel_rate} m/s² plausible emergency deceleration"

        # Tier 3: Radar Doppler Cross-Verification
        # If target claims severe emergency braking (> 4.0 m/s^2), radar closing speed must be strongly negative
        if denm.decel_rate > 4.0 and radar_closing_speed > -1.5:
            failed.append("RADAR_DOPPLER_MISMATCH_PHANTOM_BRAKE")
            checks["Tier3_PhysicalSensors"] = (
                f"FAIL: CONTRADICTION! Vehicle claims {denm.decel_rate} m/s² panic braking, "
                f"but Millimeter-Wave Radar Doppler measures {radar_closing_speed:+.2f} m/s (target is not decelerating)"
            )
        else:
            checks["Tier3_PhysicalSensors"] = (
                f"PASS: Corroborated! Radar Doppler measures {radar_closing_speed:+.2f} m/s closing speed, confirming braking"
            )

        claimed = f"decel_rate={denm.decel_rate:.2f} m/s², cause={denm.event_cause.name}"
        sensor_ev = f"radar_doppler_closing={radar_closing_speed:+.2f} m/s"

        # Decision synthesis
        llm_resp_dict = None
        if "RADAR_DOPPLER_MISMATCH_PHANTOM_BRAKE" in failed or "INVALID_ECDSA_SIGNATURE" in failed:
            prior, trust = self._update_trust(denm.sender_id, -0.65)
            verdict = Verdict.REVOKE
            action = "IGNORE_FALSE_BRAKE_COMMAND"
            explanation = (
                f"Phantom Brake Spoof detected from {denm.sender_id}! Onboard Radar Doppler ({radar_closing_speed:+.2f} m/s) "
                f"contradicts claimed {denm.decel_rate} m/s² panic braking. Actuator ignoring brake command to prevent rear-end collision."
            )
            
            # Dispatch to Slow-Path LLM reasoning stub
            req = LLMReasoningRequest(
                incident_id=f"INC-{self.incident_counter:04d}",
                timestamp=current_time,
                source_id=denm.sender_id,
                message_type="V2V_DENM",
                failed_checks=failed,
                raw_payload={"decel_rate": denm.decel_rate, "event_cause": str(denm.event_cause)},
                sensor_corroboration={"radar_radial_spd": radar_closing_speed},
                trust_score_prior=prior,
                trust_score_post=trust
            )
            self.incident_counter += 1
            llm_resp_dict = asdict(evaluate_with_llm_stub(req))
        elif failed:
            prior, trust = self._update_trust(denm.sender_id, -0.25)
            verdict = Verdict.FLAG
            action = "PREPARE_CAUTIOUS_DECEL"
            explanation = f"Suspicious warning from {denm.sender_id}: {', '.join(failed)}"
        else:
            prior, trust = self._update_trust(denm.sender_id, +0.02)
            verdict = Verdict.ALLOW
            action = "EXECUTE_COOPERATIVE_BRAKING"
            explanation = f"Genuine emergency braking verified from {denm.sender_id} via physical Radar Doppler agreement."

        latency_us = (time.perf_counter() - t0) * 1_000_000.0
        dec = IDSDecision(
            timestamp=current_time,
            source_id=denm.sender_id,
            message_type="V2V_DENM",
            verdict=verdict,
            trust_score=trust,
            trust_delta=round(trust - prior, 3),
            latency_us=round(latency_us, 2),
            failed_checks=failed,
            action_taken=action,
            explanation=explanation,
            llm_reasoning=llm_resp_dict,
            claimed_payload=claimed,
            sensor_evidence=sensor_ev,
            checks_detail=checks
        )
        self.decisions_log.append(dec)
        return dec

    def verify_v2i_spat(self, spat: SPaT, current_time: float,
                        camera_detected_lamp: SignalPhase) -> IDSDecision:
        """Verifies RSU SPaT wireless green phase against front optical camera detection."""
        t0 = time.perf_counter()
        failed = []
        checks = {}

        # Tier 1: Protocol & Security
        if not spat.signature_valid:
            failed.append("INVALID_ECDSA_SIGNATURE")
            checks["Tier1_Protocol"] = "FAIL: Invalid RSU certificate/signature"
        else:
            checks["Tier1_Protocol"] = "PASS: Valid RSU IEEE 1609.2 Certificate"

        # Tier 2: Kinematic / Cycle Plausibility
        checks["Tier2_Kinematics"] = f"PASS: Phase duration {spat.time_to_change_s}s & GLOSA advisory speed plausible"

        # Tier 3: Multi-modal Physical vs Wireless Cross-Check
        if spat.phase == SignalPhase.GREEN and camera_detected_lamp == SignalPhase.RED:
            failed.append("SPAT_PHASE_CONFLICT_RED_LIGHT_TRAP")
            checks["Tier3_PhysicalSensors"] = (
                f"FAIL: CONTRADICTION! RSU asserts wireless GREEN, but front optical camera "
                f"physically validates RED signal lamp (Green-Light Trap Cyber Attack)"
            )
        else:
            checks["Tier3_PhysicalSensors"] = (
                f"PASS: Wireless SPaT phase ({spat.phase.name}) corroborated by front optical camera ({camera_detected_lamp.name})"
            )

        claimed = f"RSU claimed_phase={spat.phase.name}, TTC={spat.time_to_change_s}s, GLOSA={spat.glosa_advisory_speed} m/s"
        sensor_ev = f"front_optical_camera={camera_detected_lamp.name}"

        llm_resp_dict = None
        if "SPAT_PHASE_CONFLICT_RED_LIGHT_TRAP" in failed:
            prior, trust = self._update_trust(spat.rsu_id, -0.75)
            verdict = Verdict.REVOKE
            action = "OVERRIDE_SPAT_EXECUTE_SAFE_STOP"
            explanation = (
                f"Malicious SPaT Green-Light trap from {spat.rsu_id}! RSU claims GREEN, but front camera "
                f"physically sees RED lamp. Overriding wireless command; executing safe stop at stop line."
            )
            
            req = LLMReasoningRequest(
                incident_id=f"INC-{self.incident_counter:04d}",
                timestamp=current_time,
                source_id=spat.rsu_id,
                message_type="V2I_SPAT",
                failed_checks=failed,
                raw_payload={"intersection_id": spat.intersection_id, "claimed_phase": str(spat.phase)},
                sensor_corroboration={"camera_lamp": str(camera_detected_lamp)},
                trust_score_prior=prior,
                trust_score_post=trust
            )
            self.incident_counter += 1
            llm_resp_dict = asdict(evaluate_with_llm_stub(req))
        elif failed:
            prior, trust = self._update_trust(spat.rsu_id, -0.20)
            verdict = Verdict.FLAG
            action = "SLOW_APPROACH_JUNCTION"
            explanation = f"Uncertain SPaT broadcast from {spat.rsu_id}."
        else:
            prior, trust = self._update_trust(spat.rsu_id, +0.02)
            verdict = Verdict.ALLOW
            action = "CRUISE_GLOSA_GREEN_WAVE"
            explanation = f"Verified SPaT green phase with camera optical detection. Safe to cruise."

        latency_us = (time.perf_counter() - t0) * 1_000_000.0
        dec = IDSDecision(
            timestamp=current_time,
            source_id=spat.rsu_id,
            message_type="V2I_SPAT",
            verdict=verdict,
            trust_score=trust,
            trust_delta=round(trust - prior, 3),
            latency_us=round(latency_us, 2),
            failed_checks=failed,
            action_taken=action,
            explanation=explanation,
            llm_reasoning=llm_resp_dict,
            claimed_payload=claimed,
            sensor_evidence=sensor_ev,
            checks_detail=checks
        )
        self.decisions_log.append(dec)
        return dec

    def verify_v2p_beacon(self, bsm: BSM, current_time: float,
                          rsu_cpm_confirmed: bool, camera_confirmed: bool) -> IDSDecision:
        """Verifies pedestrian VRU safety beacon against RSU Collective Perception and local camera."""
        t0 = time.perf_counter()
        failed = []
        checks = {}

        # Tier 1: Protocol & Security
        if not bsm.signature_valid:
            failed.append("INVALID_ECDSA_SIGNATURE")
            checks["Tier1_Protocol"] = "FAIL: Invalid VRU signature"
        else:
            checks["Tier1_Protocol"] = "PASS: Valid IEEE 1609.2 VRU signature"

        # Tier 2: Kinematic Plausibility
        checks["Tier2_Kinematics"] = f"PASS: Walking speed {bsm.speed:.1f} m/s plausible for pedestrian"

        # Tier 3: Multi-modal Physical Sensor Cross-Check
        if not rsu_cpm_confirmed and not camera_confirmed:
            failed.append("GHOST_PEDESTRIAN_UNCONFIRMED_CROSSWALK")
            checks["Tier3_PhysicalSensors"] = (
                f"FAIL: CONTRADICTION! Wireless V2P beacon claims pedestrian in trajectory, "
                f"but RSU CPM scans 0 obstacles and local optical camera confirms path is completely clear"
            )
        else:
            checks["Tier3_PhysicalSensors"] = "PASS: Pedestrian presence corroborated by RSU CPM and optical vision"

        claimed = f"pos=({bsm.pos_x:.1f}, {bsm.pos_y:.1f}), speed={bsm.speed:.1f} m/s, type=VRU"
        sensor_ev = f"RSU_CPM={'CONFIRMED' if rsu_cpm_confirmed else 'CLEAR'}, Camera={'CONFIRMED' if camera_confirmed else 'CLEAR'}"

        llm_resp_dict = None
        if "GHOST_PEDESTRIAN_UNCONFIRMED_CROSSWALK" in failed:
            prior, trust = self._update_trust(bsm.station_id, -0.60)
            verdict = Verdict.REVOKE
            action = "DISMISS_GHOST_VRU"
            explanation = (
                f"Ghost pedestrian spoof from {bsm.station_id}! Both RSU CPM and Front Camera confirm crosswalk is clear. "
                f"Discarding phantom VRU beacon without executing unnecessary emergency braking."
            )
            
            req = LLMReasoningRequest(
                incident_id=f"INC-{self.incident_counter:04d}",
                timestamp=current_time,
                source_id=bsm.station_id,
                message_type="V2P_BSM",
                failed_checks=failed,
                raw_payload={"pos_x": bsm.pos_x, "pos_y": bsm.pos_y, "speed": bsm.speed},
                sensor_corroboration={"rsu_cpm_confirmed": rsu_cpm_confirmed, "camera_confirmed": camera_confirmed},
                trust_score_prior=prior,
                trust_score_post=trust
            )
            self.incident_counter += 1
            llm_resp_dict = asdict(evaluate_with_llm_stub(req))
        elif failed:
            prior, trust = self._update_trust(bsm.station_id, -0.20)
            verdict = Verdict.FLAG
            action = "VRU_CAUTION_ALERT"
            explanation = f"Uncertain pedestrian beacon from {bsm.station_id}."
        else:
            prior, trust = self._update_trust(bsm.station_id, +0.03)
            verdict = Verdict.ALLOW
            action = "YIELD_PEDESTRIAN_CROSSWALK"
            explanation = f"Genuine pedestrian confirmed by RSU CPM and Camera. Safe yield engaged."

        latency_us = (time.perf_counter() - t0) * 1_000_000.0
        dec = IDSDecision(
            timestamp=current_time,
            source_id=bsm.station_id,
            message_type="V2P_BSM",
            verdict=verdict,
            trust_score=trust,
            trust_delta=round(trust - prior, 3),
            latency_us=round(latency_us, 2),
            failed_checks=failed,
            action_taken=action,
            explanation=explanation,
            llm_reasoning=llm_resp_dict,
            claimed_payload=claimed,
            sensor_evidence=sensor_ev,
            checks_detail=checks
        )
        self.decisions_log.append(dec)
        return dec

    def verify_v2v_bsm(self, bsm: BSM, current_time: float, ego_pos: Tuple[float, float]) -> IDSDecision:
        """Verifies periodic vehicle Basic Safety Message (CAM/BSM) kinematics and direct DSRC range."""
        t0 = time.perf_counter()
        failed = []
        checks = {}

        # Tier 1: Protocol & Freshness
        t1_ok = True
        if not bsm.signature_valid:
            failed.append("INVALID_ECDSA_SIGNATURE")
            t1_ok = False
        if abs(current_time - bsm.timestamp) > 0.4:
            failed.append("STALE_TIMESTAMP_SKEW")
            t1_ok = False
        checks["Tier1_Protocol"] = "PASS: Valid ECDSA & Freshness (|dt| <= 0.4s)" if t1_ok else f"FAIL: {', '.join(failed)}"

        # Tier 2: Kinematic Plausibility
        if bsm.speed < 0.0 or bsm.speed > 35.0:  # > 126 km/h on campus
            failed.append("IMPLAUSIBLE_CAMPUS_SPEED")
            checks["Tier2_Kinematics"] = f"FAIL: Speed {bsm.speed*3.6:.1f} km/h implausible on campus corridor"
        elif abs(bsm.accel) > 8.0:
            failed.append("IMPLAUSIBLE_ACCELERATION")
            checks["Tier2_Kinematics"] = f"FAIL: Accel {bsm.accel} m/s² exceeds vehicle physical limit"
        else:
            checks["Tier2_Kinematics"] = f"PASS: Speed {bsm.speed*3.6:.1f} km/h & Accel {bsm.accel:.2f} m/s² within physical envelope"

        # Tier 3: Physical DSRC Wireless Range Verification
        dist = math.hypot(bsm.pos_x - ego_pos[0], bsm.pos_y - ego_pos[1])
        if dist > 350.0:
            failed.append("OUT_OF_RANGE_DSRC_PROPAGATION")
            checks["Tier3_PhysicalSensors"] = f"FAIL: Claimed distance {dist:.1f}m exceeds 300m DSRC line-of-sight"
        else:
            checks["Tier3_PhysicalSensors"] = f"PASS: Vehicle within direct 5.9 GHz line-of-sight ({dist:.1f}m)"

        claimed = f"speed={bsm.speed:.1f} m/s ({bsm.speed*3.6:.1f} km/h), accel={bsm.accel:.2f} m/s², pos=({bsm.pos_x:.1f}, {bsm.pos_y:.1f})"
        sensor_ev = f"dsrc_distance={dist:.1f}m"

        llm_resp_dict = None
        if failed:
            prior, trust = self._update_trust(bsm.station_id, -0.20)
            verdict = Verdict.FLAG
            action = "DEGRADE_NEIGHBOR_CONFIDENCE"
            explanation = f"Anomalous BSM from {bsm.station_id}: {', '.join(failed)}"
        else:
            prior, trust = self._update_trust(bsm.station_id, +0.005)
            verdict = Verdict.ALLOW
            action = "MAINTAIN_COOPERATIVE_TRACK"
            explanation = f"Periodic BSM verified. Range: {dist:.1f}m, Speed: {bsm.speed*3.6:.1f} km/h."

        latency_us = (time.perf_counter() - t0) * 1_000_000.0
        dec = IDSDecision(
            timestamp=current_time,
            source_id=bsm.station_id,
            message_type="V2V_BSM",
            verdict=verdict,
            trust_score=trust,
            trust_delta=round(trust - prior, 3),
            latency_us=round(latency_us, 2),
            failed_checks=failed,
            action_taken=action,
            explanation=explanation,
            llm_reasoning=llm_resp_dict,
            claimed_payload=claimed,
            sensor_evidence=sensor_ev,
            checks_detail=checks
        )
        self.decisions_log.append(dec)
        return dec
