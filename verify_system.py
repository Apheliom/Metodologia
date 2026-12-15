import sys
import core.radio_channel as rc
import core.transmitter as tx
import attacks.jammer as jam
import attacks.spoofer as spf
import defense.detector as det
import defense.fhss_controller as fhss

print("1. All imports verified.")

# Test channel and transmitter
channel = rc.RadioChannel()
transmitter = tx.TacticalTransmitter()
packet = transmitter.build_packet(1.0)
assert packet.hmac_token is not None
print("2. TelemetryPacket and HMAC generation verified.")

# Test Jammer
jammer = jam.ElectronicJammer()
jammer.activate(target_channel=1, power_dbm=40.0)
j_wave, j_power = jammer.generate_interference(1, channel.sampling_rate_hz, channel.n_samples)
assert j_wave is not None
print("3. Jammer interference synthesis verified.")

# Test Spoofer
spoofer = spf.TacticalSpoofer()
spoofer.activate(target_channel=1)
spoofed = spoofer.intercept_and_spoof(1, packet)
assert spoofed is not None
print("4. Spoofer interception verified.")

# Test Detector
detector = det.TacticalAnomalyDetector()
c_state = channel.propagate(packet, 23.0, 1, j_wave, j_power)
res = detector.analyze(c_state)
assert res.is_anomaly
print(f"5. Anomaly detector verified: Threat={res.threat_category}, SNR={res.snr_db:.1f} dB")

# Test FHSS & Q-Learning
controller = fhss.FHSSController()
new_ch, hop_evt = controller.process_telemetry_cycle(res, 1.0)
# Second tick to trigger persistence threshold
new_ch, hop_evt = controller.process_telemetry_cycle(res, 2.0)
assert new_ch is not None
print(f"6. FHSS conmutation verified: Switched to CH-{new_ch}, Latency={hop_evt.reaction_latency_ms} ms, Q-val={hop_evt.q_value_target}")

print("ALL SYSTEM VERIFICATIONS PASSED!")
