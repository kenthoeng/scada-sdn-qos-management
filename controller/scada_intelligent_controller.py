from ryu.base import app_manager
from ryu.controller import ofp_event
from ryu.controller.handler import CONFIG_DISPATCHER, MAIN_DISPATCHER, DEAD_DISPATCHER, set_ev_cls
from ryu.ofproto import ofproto_v1_3
from ryu.lib import hub
from ryu.lib.packet import packet, ethernet, ipv4
from ryu.topology import event
from neo4j import GraphDatabase
import joblib
import pandas as pd
import numpy as np
import os
from datetime import datetime

BASE_DIR = os.path.expanduser("~/scada_sdn_project")
MODEL_PATH = os.path.join(BASE_DIR, "ml_model/xgboost_scada.pkl")
SCALER_PATH = os.path.join(BASE_DIR, "ml_model/minmax_scaler.pkl")

# --- KONEKTOR NEO4J (DENGAN LOGGING) ---
class Neo4jConnector:
    def __init__(self, uri, user, password):
        try:
            self.driver = GraphDatabase.driver(uri, auth=(user, password))
            print(">>> [Neo4j] Terkoneksi ke Database")
        except Exception as e:
            print(f"!!! [Neo4j] Gagal koneksi: {e}")

    def close(self):
        self.driver.close()

    # [BARU] Fungsi Mencatat Log ke Database
    def create_log(self, message, category="info"):
        timestamp = datetime.now().strftime("%H:%M:%S")
        try:
            with self.driver.session() as session:
                session.run(
                    "CREATE (l:Log {message: $msg, category: $cat, time: $time, timestamp: timestamp()})",
                    msg=message, cat=category, time=timestamp
                )
        except: pass

    def add_link(self, src, dst):
        try:
            with self.driver.session() as session:
                # Cek dulu apakah link sudah ada biar ga spam log
                result = session.run(
                    "MATCH (a:Switch {dpid: $src})-[r:CONNECTED_TO]-(b:Switch {dpid: $dst}) RETURN r",
                    src=src, dst=dst
                )
                if result.peek() is None:
                    session.run(
                        "MERGE (a:Switch {dpid: $src}) MERGE (b:Switch {dpid: $dst}) "
                        "MERGE (a)-[:CONNECTED_TO]->(b) "
                        "SET a.status = 'safe', b.status = 'safe', a.type='switch', b.type='switch'",
                        src=src, dst=dst
                    )
                    self.create_log(f"Link Terhubung: S{int(src)} <--> S{int(dst)}", "success")
        except: pass

    def add_host_connection(self, switch_dpid, host_mac):
        try:
            with self.driver.session() as session:
                # Cek biar ga spam log host
                result = session.run("MATCH (h:Host {mac: $mac}) RETURN h", mac=host_mac)
                if result.peek() is None:
                    session.run(
                        "MERGE (s:Switch {dpid: $sw_dpid}) "
                        "MERGE (h:Host {mac: $h_mac}) "
                        "MERGE (h)-[:PLUGGED_IN]->(s) "
                        "SET h.type='host', h.label=$h_mac",
                        sw_dpid=switch_dpid, h_mac=host_mac
                    )
                    self.create_log(f"Host Terdeteksi: {host_mac} di S{int(switch_dpid)}", "info")
        except: pass

    def delete_link(self, src, dst):
        try:
            with self.driver.session() as session:
                session.run(
                    "MATCH (a:Switch {dpid: $src})-[r:CONNECTED_TO]-(b:Switch {dpid: $dst}) DELETE r",
                    src=src, dst=dst
                )
                self.create_log(f"ALERT: Link Putus! S{int(src)} -/- S{int(dst)}", "danger")
        except: pass

    def set_switch_status(self, dpid, status):
        try:
            with self.driver.session() as session:
                session.run(
                    "MERGE (a:Switch {dpid: $dpid}) SET a.status = $status",
                    dpid=dpid, status=status
                )
        except: pass

class ScadaIntelligentController(app_manager.RyuApp):
    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]

    def __init__(self, *args, **kwargs):
        super(ScadaIntelligentController, self).__init__(*args, **kwargs)
        self.mac_to_port = {}
        self.datapaths = {}
        self.db = Neo4jConnector("bolt://localhost:7687", "neo4j", "passwordpln")
        self.active_attacks = {} # Agar log serangan tidak spam (muncul sekali per kejadian)

        print(">>> [AI] Memuat Model...")
        try:
            self.model = joblib.load(MODEL_PATH)
            self.scaler = joblib.load(SCALER_PATH)
            print(">>> [AI] Model SIAP!")
        except: 
            print("!!! [AI] Gagal Load Model")
            self.model = None

        self.monitor_thread = hub.spawn(self._monitor)

    def _monitor(self):
        while True:
            for dp in self.datapaths.values():
                self._request_stats(dp)
            hub.sleep(2) 

    def _request_stats(self, datapath):
        parser = datapath.ofproto_parser
        req = parser.OFPFlowStatsRequest(datapath)
        datapath.send_msg(req)

    @set_ev_cls(ofp_event.EventOFPFlowStatsReply, MAIN_DISPATCHER)
    def _flow_stats_reply_handler(self, ev):
        if self.model is None: return
        body = ev.msg.body
        datapath = ev.msg.datapath
        dpid = datapath.id
        parser = datapath.ofproto_parser
        ofproto = datapath.ofproto

        congestion_detected = False

        for stat in body:
            if stat.priority == 1 and stat.packet_count > 10:
                input_data = pd.DataFrame(
                    [[stat.packet_count, stat.byte_count, stat.duration_sec]],
                    columns=['packet_count', 'byte_count', 'duration_sec']
                )
                try:
                    input_scaled = self.scaler.transform(input_data)
                    prediction = self.model.predict(input_scaled)[0]

                    if prediction == 0: 
                        congestion_detected = True
                        
                        # Cek agar log tidak spam (hanya log jika belum tercatat dalam 10 detik terakhir)
                        if dpid not in self.active_attacks:
                            msg = f"SERANGAN DETECTED: Switch {dpid} (Bytes: {stat.byte_count})"
                            print(f"!!! [AI ALERT] {msg}")
                            self.db.create_log(msg, "danger")
                            self.active_attacks[dpid] = True
                            self.db.set_switch_status(dpid, "danger")

                        match = stat.match
                        mod = parser.OFPFlowMod(
                            datapath=datapath, cookie=stat.cookie, 
                            command=ofproto.OFPFC_MODIFY, 
                            match=match, instructions=[], 
                            hard_timeout=10, idle_timeout=5
                        )
                        datapath.send_msg(mod)
                except: pass
        
        if not congestion_detected:
             if dpid in self.active_attacks:
                 self.db.create_log(f"Serangan Berhenti di Switch {dpid}", "success")
                 del self.active_attacks[dpid]
             self.db.set_switch_status(dpid, "safe")

    @set_ev_cls(ofp_event.EventOFPStateChange, [MAIN_DISPATCHER, DEAD_DISPATCHER])
    def _state_change_handler(self, ev):
        datapath = ev.datapath
        if ev.state == MAIN_DISPATCHER:
            if datapath.id not in self.datapaths: self.datapaths[datapath.id] = datapath
        elif ev.state == DEAD_DISPATCHER:
            if datapath.id in self.datapaths: del self.datapaths[datapath.id]

    @set_ev_cls(ofp_event.EventOFPSwitchFeatures, CONFIG_DISPATCHER)
    def switch_features_handler(self, ev):
        datapath = ev.msg.datapath
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        match = parser.OFPMatch()
        actions = [parser.OFPActionOutput(ofproto.OFPP_CONTROLLER, ofproto.OFPCML_NO_BUFFER)]
        self.add_flow(datapath, 0, match, actions)

    def add_flow(self, datapath, priority, match, actions, buffer_id=None, idle_timeout=0):
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        inst = [parser.OFPInstructionActions(ofproto.OFPIT_APPLY_ACTIONS, actions)]
        if buffer_id:
            mod = parser.OFPFlowMod(datapath=datapath, buffer_id=buffer_id,
                                    priority=priority, match=match,
                                    instructions=inst, idle_timeout=idle_timeout)
        else:
            mod = parser.OFPFlowMod(datapath=datapath, priority=priority,
                                    match=match, instructions=inst, idle_timeout=idle_timeout)
        datapath.send_msg(mod)

    @set_ev_cls(ofp_event.EventOFPPacketIn, MAIN_DISPATCHER)
    def _packet_in_handler(self, ev):
        msg = ev.msg
        datapath = msg.datapath
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        in_port = msg.match['in_port']
        pkt = packet.Packet(msg.data)
        eth = pkt.get_protocol(ethernet.ethernet)
        
        if eth.ethertype == 35020 or eth.ethertype == 34525: return

        dst = eth.dst
        src = eth.src
        dpid = datapath.id
        
        if not src.startswith("ff:"):
             self.db.add_host_connection(dpid, src)

        self.mac_to_port.setdefault(dpid, {})
        self.mac_to_port[dpid][src] = in_port

        if dst in self.mac_to_port[dpid]: out_port = self.mac_to_port[dpid][dst]
        else: out_port = ofproto.OFPP_FLOOD

        actions = [parser.OFPActionOutput(out_port)]

        if out_port != ofproto.OFPP_FLOOD:
            match = parser.OFPMatch(in_port=in_port, eth_dst=dst)
            if msg.buffer_id != ofproto.OFP_NO_BUFFER:
                self.add_flow(datapath, 1, match, actions, msg.buffer_id, idle_timeout=20)
                return 
            else:
                self.add_flow(datapath, 1, match, actions, idle_timeout=20)
        
        data = None
        if msg.buffer_id == ofproto.OFP_NO_BUFFER:
            data = msg.data
            
        out = parser.OFPPacketOut(datapath=datapath, buffer_id=msg.buffer_id,
                                  in_port=in_port, actions=actions, data=data)
        datapath.send_msg(out)

    @set_ev_cls(event.EventLinkAdd, MAIN_DISPATCHER)
    def link_add_handler(self, ev):
        self.db.add_link(ev.link.src.dpid, ev.link.dst.dpid)
    
    @set_ev_cls(event.EventLinkDelete, MAIN_DISPATCHER)
    def link_delete_handler(self, ev):
        self.db.delete_link(ev.link.src.dpid, ev.link.dst.dpid)
