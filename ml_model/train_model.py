import pandas as pd
import numpy as np
from xgboost import XGBClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler, LabelEncoder
from sklearn.metrics import accuracy_score, classification_report
import joblib
import os

# --- KONFIGURASI PATH ---
BASE_DIR = os.path.expanduser("~/scada_sdn_project")
DATASET_PATH = os.path.join(BASE_DIR, "dataset/traffic_data.csv")
MODEL_PATH = os.path.join(BASE_DIR, "ml_model/xgboost_scada.pkl")
SCALER_PATH = os.path.join(BASE_DIR, "ml_model/minmax_scaler.pkl")

def train():
    print(">>> Membaca Dataset...")
    # 1. Load Data
    df = pd.read_csv(DATASET_PATH)

    # Bersihkan data (jika ada baris kosong)
    df.dropna(inplace=True)

    print(f"Total Data: {len(df)} baris")
    print("Contoh Data:\n", df.head())

    # 2. Tentukan Fitur (X) dan Target (y)
    # Fitur: packet_count, byte_count, duration_sec
    # Kita abaikan timestamp, dpid, dan flow_id karena itu cuma identitas
    X = df[['packet_count', 'byte_count', 'duration_sec']]
    y = df['label']

    # 3. Encoding Label (Ubah NORMAL/CONGESTION jadi 0/1)
    le = LabelEncoder()
    y = le.fit_transform(y)
    # Simpan info mapping agar kita tahu 0 itu apa, 1 itu apa
    print(f"Mapping Label: {dict(zip(le.classes_, le.transform(le.classes_)))}")

    # 4. Split Data (80% Latihan, 20% Ujian)
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    # 5. Min-Max Scaling (Sesuai Referensi Jurnal)
    # Penting: Kita simpan scaler-nya agar Controller nanti pakai skala yang sama
    scaler = MinMaxScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    # 6. Latih XGBoost
    print(">>> Sedang melatih XGBoost...")
    model = XGBClassifier(use_label_encoder=False, eval_metric='logloss')
    model.fit(X_train_scaled, y_train)

    # 7. Evaluasi (Ujian)
    y_pred = model.predict(X_test_scaled)
    acc = accuracy_score(y_test, y_pred)
    print(f"\n=== HASIL EVALUASI ===")
    print(f"Akurasi Model: {acc * 100:.2f}%")
    print("\nDetail Laporan:")
    print(classification_report(y_test, y_pred, target_names=le.classes_))

    # 8. Simpan Model & Scaler
    print(f">>> Menyimpan model ke folder ml_model/...")
    joblib.dump(model, MODEL_PATH)
    joblib.dump(scaler, SCALER_PATH)
    print("SELESAI! Model siap digunakan oleh Ryu Controller.")

if __name__ == "__main__":
    train()
