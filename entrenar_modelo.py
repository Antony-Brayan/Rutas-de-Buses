"""Genera datos simulados de viajes y entrena el modelo de tiempo de llegada (ETA)."""
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error

BASE = Path(__file__).parent


def entrenar():
    np.random.seed(42)
    (BASE / "data").mkdir(exist_ok=True)
    (BASE / "models").mkdir(exist_ok=True)

    # 1. Datos simulados (luego se reemplazan por datos reales del GPS)
    n = 2000
    df = pd.DataFrame({
        "distancia_km": np.random.uniform(0.5, 15, n).round(2),
        "hora": np.random.randint(5, 23, n),
        "dia_semana": np.random.randint(0, 7, n),          # 0 = lunes
        "paraderos_intermedios": np.random.randint(0, 12, n),
    })
    hora_punta = df["hora"].isin([7, 8, 18, 19]).astype(int)
    fin_de_semana = (df["dia_semana"] >= 5).astype(int)
    df["minutos"] = (df["distancia_km"] * 3 + df["paraderos_intermedios"] * 1.5
                     + hora_punta * 10 - fin_de_semana * 3
                     + np.random.normal(0, 3, n)).clip(1).round(1)
    df.to_csv(BASE / "data" / "viajes.csv", index=False)
    print("Datos guardados en data/viajes.csv:", len(df), "registros")

    # 2. Entrenamiento
    X, y = df.drop(columns="minutos"), df["minutos"]
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42)
    modelo = RandomForestRegressor(n_estimators=100, random_state=42).fit(X_tr, y_tr)

    # 3. Evaluación
    mae = mean_absolute_error(y_te, modelo.predict(X_te))
    print(f"Error promedio: {mae:.2f} minutos")

    # 4. Guardar modelo
    joblib.dump(modelo, BASE / "models" / "eta.pkl")
    print("Modelo guardado en models/eta.pkl")
    return modelo


if __name__ == "__main__":
    entrenar()
