import time
import sys
from scapy.all import IP, TCP, UDP, send, Raw

# IP Master Station (h1)
TARGET_IP = "10.0.0.1" 

def generate_scada():
    """Simulasi IEC 104: Paket Kecil, Stabil (mirip detak jantung)"""
    print(f">>> [SCADA MODE] Mengirim telemetry ke {TARGET_IP}:2404...")
    seq = 0
    while True:
        # Payload kecil (50 bytes)
        payload = f"IEC104_SEQ_{seq}_DATA_VOLTAGE_NORMAL"
        pkt = IP(dst=TARGET_IP)/TCP(dport=2404)/Raw(load=payload)
        send(pkt, verbose=0)
        print(f"Sent SCADA Packet #{seq}")
        seq += 1
        time.sleep(1) # Interval 1 detik

def generate_cctv():
    """Simulasi CCTV: Paket Besar, Cepat (memenuhi bandwidth)"""
    print(f">>> [CCTV MODE] Mengirim video stream ke {TARGET_IP}:5000...")
    while True:
        # Payload besar (1KB berulang)
        payload = "VIDEO_FRAME_DATA_" * 50 
        pkt = IP(dst=TARGET_IP)/UDP(dport=5000)/Raw(load=payload)
        send(pkt, verbose=0)
        # Kirim sangat cepat (Burst)
        time.sleep(0.05) 

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Gunakan: python3 traffic_gen.py [scada|cctv]")
        sys.exit(1)

    mode = sys.argv[1]
    if mode == "scada":
        generate_scada()
    elif mode == "cctv":
        generate_cctv()
    else:
        print("Mode salah! Pilih 'scada' atau 'cctv'")
