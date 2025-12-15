# SCADA-SDN-QoS-Manager

## Advanced Visualization & HMI for SCADA Quality of Service

### Overview
**SCADA-SDN-QoS-Manager** is a cutting-edge project designed to enhance the reliability and efficiency of Supervisory Control and Data Acquisition (SCADA) systems. By integrating **Software-Defined Networking (SDN)** with **Machine Learning (ML)**, this system provides proactive Quality of Service (QoS) management.

The core innovation lies in its ability to predict network traffic patterns using ML and proactively install **OpenFlow 1.5** flow rules to ensure low latency and high reliability for critical SCADA commands. It features an advanced **Human-Machine Interface (HMI)** backed by a **Graph Database** to visualize network topology and real-time QoS metrics.

---

![System Architecture](https://drive.google.com/uc?export=view&id=1jDIJgwh14PQnIbiENje55K84qItuSrfc "System Architecture Diagram")

---

### Key Features
- **🧠 AI-Driven Traffic Prediction**
  - Utilizes Machine Learning algorithms to analyze historical traffic data.
  - Predicts network congestion and potential packet loss before they occur.
- **⚡ Proactive QoS Management**
  - Dynamically adjusts network resources using **OpenFlow 1.5**.
  - Prioritizes critical SCADA control signals over background traffic (e.g., CCTV logs).
- **🌐 Graph-Based Topology Visualization**
  - Uses a **Graph Database** to store and map complex network relationships.
  - Provides a dynamic, real-time visualization of the network state.
- **⏱️ Time-Sensitive Networking (TSN)**
  - Implements TSN principles to guarantee deterministic data delivery for industrial automation.

---

### Tech Stack

| Component | Technology | Description |
| :--- | :--- | :--- |
| **OS** | **Ubuntu 24.04.02 LTS** | Running on **VMware Workstation** |
| **SDN Controller** | **Ryu / ONOS** | OpenFlow controller logic (Python/Java) |
| **Protocol** | **OpenFlow 1.5** | Communication protocol between controller and switches |
| **Networking** | **Mininet / OVS** | Network simulation and Open vSwitch |
| **Standard** | **TSN** | Time-Sensitive Networking for deterministic latency |
| **Database** | **Graph DB (e.g., Neo4j)** | Stores topology and relationship data |
| **AI/ML** | **Python (Scikit-learn/TensorFlow)** | Traffic prediction and anomaly detection models |
| **Visualization** | **D3.js / Grafana** | Advanced HMI and dashboarding |

---

### System Architecture & Workflow

1.  **Data Acquisition**: The SDN Controller collects telemetry data (packet counts, byte counts, latency) from OpenFlow switches.
2.  **Topology Mapping**: Network links and nodes are stored dynamically in the **Graph Database** to maintain an up-to-date map of the infrastructure.
3.  **ML Inference**:
    * The **Traffic Prediction Module** analyzes incoming telemetry.
    * It forecasts traffic spikes or bandwidth bottlenecks.
4.  **Decision & Control**:
    * Based on predictions, the controller calculates optimal paths.
    * **Proactive Flow Rules** are pushed to switches via **OpenFlow 1.5**.
5.  **HMI Visualization**: The web dashboard polls the Graph DB and Controller API to render the network topology and QoS heatmaps in real-time.

---

### Getting Started

#### Prerequisites
This project is configured to run in a virtualized environment.
* **Virtualization**: VMware Workstation / VirtualBox
* **Operating System**: Ubuntu 24.04.02 LTS
* **Python**: 3.9
* **Database**: Neo4j (Community Edition)
* **Network Simulator**: Mininet

#### Installation Steps

1.  **Clone the Repository**
    ```bash
    git clone [https://github.com/your-username/SCADA-SDN-QoS-Manager.git](https://github.com/your-username/SCADA-SDN-QoS-Manager.git)
    cd SCADA-SDN-QoS-Manager
    ```

2.  **Set up the Environment (Ubuntu 24.04)**
    ```bash
    # Update system
    sudo apt-get update && sudo apt-get upgrade -y
    
    # Install dependencies (Example)
    sudo apt-get install mininet python3-pip openvswitch-switch
    pip3 install -r requirements.txt
    ```

3.  **Start the Graph Database**
    ```bash
    # Example for Neo4j
    sudo service neo4j start
    ```

4.  **Run the Simulation**
    ```bash
    # Start the SDN Controller
    python3 controller.py
    
    # In a new terminal, start Mininet topology
    sudo python3 topology.py
    ```

---

### 📊 Advanced Visualization & HMI

This project focuses on **"Advanced Visualization"** to help SCADA operators make informed decisions.

* **Dynamic Topology Map**: Nodes and links are rendered using force-directed graphs fetched from the Graph DB.
* **QoS Heatmaps**: Links change color (Green/Yellow/Red) based on real-time latency and jitter.
* **Prediction Graphs**: Visual comparison between *Actual Traffic* vs. *Predicted Traffic* to validate the ML model.

---

### Project Screenshots
<details>
<summary>📸 Click to view HMI and Simulation Screenshots</summary>

#### 1. Network Topology (Graph DB Visualization)
![Neo4j Topology](https://drive.google.com/uc?export=view&id=1NVuW7BUvexoRSfJhX_9Ir0OmZbEV5ovZ)
**Description:**
Backend visualization of the network topology captured directly from the **Neo4j Browser**. This graph validates that every node (Switch & Host) and link relationship (*Connected To*) is successfully stored in a structured manner within the Graph Database, enabling complex topology querying and mapping.

#### 2. ML Traffic Prediction Analysis
![ML Analysis](https://drive.google.com/uc?export=view&id=1SF8CBu_DrfTVd4huwXA2o5HUzSxhzlLe)
**Description:**
Performance evaluation of the AI model (**XGBoost**) utilizing a *Confusion Matrix*. The data demonstrates the model's ability to distinguish between Normal SCADA packets and DDoS Attacks with near-perfect accuracy (**Zero False Negative**), ensuring that no malicious traffic bypasses the detection system.

#### 3. SDN Controller Dashboard (HMI)
![SDN Dashboard](https://drive.google.com/uc?export=view&id=1NNoZLoY3HWxDinXBS_EaKu54EAqmMCf0)
**Description:**
The **Web HMI** dashboard designed for SCADA operators. This screenshot captures an **"Under Attack"** scenario, where the system detects an anomaly on **Switch 2 (S2)**. It provides a visual red indicator and real-time warning logs (*Early Warning System*) to alert operators immediately about the intrusion.

#### 4. QoS Performance (Latency/Throughput)
![QoS Graph](https://drive.google.com/uc?export=view&id=1XhH37nramjzeCHBZPH8KxuN-tWVL7QM0)
**Description:**
**Quality of Service (QoS)** performance graph comparing *Throughput* (Blue) and *Latency* (Red).
* **Normal:** Stable 100 Mbps throughput with low latency.
* **Attack:** During the attack (gray area), network congestion occurs (High Latency, Low Throughput).
* **Mitigation:** At the 20th second, the AI triggers an automatic block, restoring network performance (**Recovery**) to optimal levels even while the attack persists.

</details>

---

### 📹 Demo Video

Watch the system in action, demonstrating proactive QoS management during a simulated SCADA traffic storm.

👉 **[Click Here to Watch the Simulation Video](https://drive.google.com/file/d/17ctl7q1kZYXB_zDTW0XGWLV009i6l_pS/view?usp=sharing)** 👈

---

### Future Improvements
- Integration of **Deep Reinforcement Learning (DRL)** for autonomous routing.
- Support for **P4** programmable switches for more granular packet processing.
- Enhanced **Cybersecurity** modules to detect DDoS attacks using the existing ML engine.

---

## 👥 Authors & Academic Information

### 👨‍💻 Project Authors (Group Project)

This project was developed as a **group-based academic project** by students of **Institut Teknologi Sepuluh Nopember (ITS), Surabaya, Indonesia**.

| Name | Student ID |
|------|------------|
| **Adellia Refi K** | **2042221133** |
| **Muhammad Ilham Nur Z** | **2042221136** |

---

### 👨‍🏫 Academic Supervisor

**Ir. Dwi Oktavianto Wahyu Nugroho, S.T., M.T.**  
**NPP:** 1983201711054  

---

### 🏫 Institution

**Institut Teknologi Sepuluh Nopember (ITS)**  
Surabaya, Indonesia  

---

### 📘 Project Context

This project was developed for academic purposes as part of coursework and research activities related to:

- Advanced Visualization & Human-Machine Interface (HMI)
- Software-Defined Networking (SDN)
- Quality of Service (QoS) Management for SCADA Systems
- Industrial Networking and Cyber-Physical Systems

All system implementations, simulations, and evaluations were conducted in a **virtualized laboratory environment** using open-source technologies such as **Mininet, OpenFlow, Neo4j, and Python-based Machine Learning frameworks**.

---

### ⚠️ Disclaimer

This repository is intended **for educational and research purposes only**.  
The SCADA scenarios, attack simulations, and network configurations are designed for **laboratory experimentation** and should **not be deployed directly in production industrial environments** without proper validation and security assessment.

---

### 📜 License

This project is released for **academic and educational use**.  
Please provide appropriate citation if used in coursework, research, or derivative projects.

---

### Acknowledgments
- **Topic**: Advanced Visualization and HMI / SDN for SCADA QoS.
- **Tools**: Mininet, OpenFlow, and the Open Source SDN community.

---
