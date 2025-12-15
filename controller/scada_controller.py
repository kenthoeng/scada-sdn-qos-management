from ryu.base import app_manager
from ryu.controller import ofp_event
from ryu.controller.handler import CONFIG_DISPATCHER, MAIN_DISPATCHER, set_ev_cls
from ryu.ofproto import ofproto_v1_3
from ryu.lib.packet import packet, ethernet
from ryu.topology import event
from ryu.topology.api import get_switch, get_link
from neo4j import GraphDatabase
import time

# --- KONEKSI KE NEO4J ---
class Neo4jConnector:
    def __init__(self, uri, user, password):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        self.driver.close()

    def add_link(self, src, dst):
        with self.driver.session() as session:
            session.run(
                "MERGE (a:Switch {dpid: $src}) "
                "MERGE (b:Switch {dpid: $dst}) "
                "MERGE (a)-[:CONNECTED_TO]->(b)",
                src=src, dst=dst
            )
            print(f"[Neo4j] Link disimpan: Switch {src} <--> Switch {dst}")

class ScadaPLNController(app_manager.RyuApp):
    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]

    def __init__(self, *args, **kwargs):
        super(ScadaPLNController, self).__init__(*args, **kwargs)
        # Koneksi ke Docker Neo4j
        self.db = Neo4jConnector("bolt://localhost:7687", "neo4j", "passwordpln")
        # Tabel MAC Address (Switching Table)
        self.mac_to_port = {}

    # 1. SAAT SWITCH TERHUBUNG (Handshake)
    @set_ev_cls(ofp_event.EventOFPSwitchFeatures, CONFIG_DISPATCHER)
    def switch_features_handler(self, ev):
        datapath = ev.msg.datapath
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser

        # Pasang aturan "Table-Miss": Jika tidak tahu tujuannya, tanya Controller
        match = parser.OFPMatch()
        actions = [parser.OFPActionOutput(ofproto.OFPP_CONTROLLER,
                                          ofproto.OFPCML_NO_BUFFER)]
        self.add_flow(datapath, 0, match, actions)

    def add_flow(self, datapath, priority, match, actions, buffer_id=None):
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        inst = [parser.OFPInstructionActions(ofproto.OFPIT_APPLY_ACTIONS, actions)]

        if buffer_id:
            mod = parser.OFPFlowMod(datapath=datapath, buffer_id=buffer_id,
                                    priority=priority, match=match,
                                    instructions=inst)
        else:
            mod = parser.OFPFlowMod(datapath=datapath, priority=priority,
                                    match=match, instructions=inst)
        datapath.send_msg(mod)

    # 2. LOGIKA SWITCHING (Agar Ping Berhasil)
    @set_ev_cls(ofp_event.EventOFPPacketIn, MAIN_DISPATCHER)
    def _packet_in_handler(self, ev):
        msg = ev.msg
        datapath = msg.datapath
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        in_port = msg.match['in_port']

        pkt = packet.Packet(msg.data)
        eth = pkt.get_protocol(ethernet.ethernet)

        # Abaikan paket LLDP (Link Discovery Protocol) agar tidak spam log
        if eth.ethertype == 35020:
            return

        dst = eth.dst
        src = eth.src
        dpid = datapath.id

        self.mac_to_port.setdefault(dpid, {})
        # Pelajari MAC Address sumber ada di port mana
        self.mac_to_port[dpid][src] = in_port

        # Jika tujuan sudah dikenal, kirim ke port tersebut. Jika belum, Flood (kirim ke semua)
        if dst in self.mac_to_port[dpid]:
            out_port = self.mac_to_port[dpid][dst]
        else:
            out_port = ofproto.OFPP_FLOOD

        actions = [parser.OFPActionOutput(out_port)]

        # Jika bukan flood, pasang Flow Rule agar switch ingat
        if out_port != ofproto.OFPP_FLOOD:
            match = parser.OFPMatch(in_port=in_port, eth_dst=dst)
            self.add_flow(datapath, 1, match, actions)

        data = None
        if msg.buffer_id == ofproto.OFP_NO_BUFFER:
            data = msg.data

        out = parser.OFPPacketOut(datapath=datapath, buffer_id=msg.buffer_id,
                                  in_port=in_port, actions=actions, data=data)
        datapath.send_msg(out)

    # 3. DETEKSI TOPOLOGI & KIRIM KE NEO4J
    # Fungsi ini akan berjalan ketika ada link baru terdeteksi di jaringan
    @set_ev_cls(event.EventLinkAdd, MAIN_DISPATCHER)
    def link_add_handler(self, ev):
        link = ev.link
        src_dpid = link.src.dpid
        dst_dpid = link.dst.dpid

        # Simpan ke Database Graph
        self.db.add_link(src_dpid, dst_dpid)
