from flask import Flask, render_template, jsonify
from neo4j import GraphDatabase
import os

app = Flask(__name__)
URI = "bolt://localhost:7687"
AUTH = ("neo4j", "passwordpln")

def get_db_driver():
    return GraphDatabase.driver(URI, auth=AUTH)

@app.route('/')
def index():
    return render_template('index.html')

# API LOGS (BARU)
@app.route('/api/logs')
def get_logs():
    driver = get_db_driver()
    logs = []
    try:
        with driver.session() as session:
            # Ambil 10 log terakhir
            query = "MATCH (l:Log) RETURN l.time, l.message, l.category ORDER BY l.timestamp DESC LIMIT 15"
            result = session.run(query)
            for record in result:
                logs.append({
                    "time": record["l.time"],
                    "message": record["l.message"],
                    "category": record["l.category"] # danger, success, info
                })
    except: pass
    finally: driver.close()
    return jsonify(logs)

@app.route('/api/topology')
def get_topology():
    driver = get_db_driver()
    nodes = []
    edges = []
    try:
        with driver.session() as session:
            query_nodes = """
            MATCH (n) WHERE n:Switch OR n:Host
            RETURN n.dpid AS dpid, n.mac AS mac, n.status AS status, labels(n) as labels
            """
            result_nodes = session.run(query_nodes)
            
            for record in result_nodes:
                node_labels = record["labels"]
                node_type = "switch" if "Switch" in node_labels else "host"
                status = record["status"] or "safe"

                if node_type == "switch":
                    node_id = record["dpid"]
                    label = f"S{int(node_id)}"
                else:
                    node_id = record["mac"]
                    mac_map = {
                        "00:00:00:00:00:01": "h1 (SCADA)",
                        "00:00:00:00:00:02": "h2 (RTU)",
                        "00:00:00:00:00:03": "h3 (Attacker)",
                        "00:00:00:00:00:04": "h4 (Server)"
                    }
                    label = mac_map.get(node_id, "Host")

                nodes.append({
                    "id": node_id, "label": label, "group": node_type, "status": status
                })

            query_edges = """
            MATCH (a)-[r]->(b) 
            WHERE type(r) = 'CONNECTED_TO' OR type(r) = 'PLUGGED_IN'
            RETURN 
                CASE WHEN a.dpid IS NOT NULL THEN a.dpid ELSE a.mac END as source, 
                CASE WHEN b.dpid IS NOT NULL THEN b.dpid ELSE b.mac END as target
            """
            result_edges = session.run(query_edges)
            for record in result_edges:
                edges.append({ "from": record["source"], "to": record["target"] })
                
    except: pass
    finally: driver.close()
    return jsonify({"nodes": nodes, "edges": edges})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=True)
