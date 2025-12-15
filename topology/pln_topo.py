from mininet.topo import Topo
from mininet.net import Mininet
from mininet.node import RemoteController, OVSKernelSwitch
from mininet.cli import CLI
from mininet.log import setLogLevel
from functools import partial

class PLNTopology(Topo):
    "Topologi Distribusi PLN 20kV Loop dengan 3 Switch & 4 Host"

    def build(self):
        # --- 1. SWITCH (Gardu Distribusi) ---
        # dpid format 16 digit hex agar mudah dibaca di Controller
        s1 = self.addSwitch('s1', dpid='0000000000000001') # Gardu Induk (Control)
        s2 = self.addSwitch('s2', dpid='0000000000000002') # Gardu Hubung (Field)
        s3 = self.addSwitch('s3', dpid='0000000000000003') # Gardu Distribusi (Server)

        # --- 2. HOST (Perangkat SCADA) ---
        
        # h1: Master Station (Pusat Kontrol) -> Masuk ke S1
        master = self.addHost('h1', ip='10.0.0.1/24', mac='00:00:00:00:00:01')

        # h2: RTU / Sensor Traffic (Simulasi Data Normal) -> Masuk ke S2
        rtu = self.addHost('h2', ip='10.0.0.2/24', mac='00:00:00:00:00:02')

        # h3: Attacker / CCTV Traffic (Simulasi Serangan) -> Masuk ke S2
        attacker = self.addHost('h3', ip='10.0.0.3/24', mac='00:00:00:00:00:03')
        
        # h4: Historian Server (Penyimpanan Data) -> Masuk ke S3
        server = self.addHost('h4', ip='10.0.0.4/24', mac='00:00:00:00:00:04')

        # --- 3. LINKS (Kabel Fiber Optic) ---
        
        # A. Access Links (Device ke Switch)
        self.addLink(master, s1)
        self.addLink(rtu, s2)
        self.addLink(attacker, s2)
        self.addLink(server, s3)

        # B. Backbone Links (Switch ke Switch - Membentuk LOOP Segitiga)
        self.addLink(s1, s2) # Kabel S1 - S2
        self.addLink(s2, s3) # Kabel S2 - S3
        self.addLink(s3, s1) # Kabel S3 - S1 (Penutup Loop)

def run_scada_network():
    topo = PLNTopology()

    # Menggunakan OVS Switch dengan Protokol OpenFlow 1.3
    ovs_v13 = partial(OVSKernelSwitch, protocols='OpenFlow13')

    # Inisialisasi Mininet
    net = Mininet(topo=topo, 
                  controller=RemoteController, 
                  switch=ovs_v13,
                  autoSetMacs=True) # autoSetMacs biar aman

    net.start()
    
    print("\n" + "="*50)
    print(">>> Jaringan SCADA PLN Berjalan (Loop Topology) <<<")
    print(">>> Host: h1(Master), h2(RTU), h3(Attacker), h4(Server)")
    print(">>> PENTING: Sebelum Pingall, jalankan perintah ini di CLI:")
    print("    sh ovs-vsctl set bridge s1 protocols=OpenFlow13 stp_enable=true")
    print("    sh ovs-vsctl set bridge s2 protocols=OpenFlow13 stp_enable=true")
    print("    sh ovs-vsctl set bridge s3 protocols=OpenFlow13 stp_enable=true")
    print("="*50 + "\n")

    # Masuk ke CLI Mininet
    CLI(net)
    net.stop()

if __name__ == '__main__':
    setLogLevel('info')
    run_scada_network()
