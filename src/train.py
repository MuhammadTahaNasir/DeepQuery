import os
import joblib
import pandas as pd
import numpy as np
import tensorflow as tf
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error

from src.dataset_generator import DATASET_PATH, SCALER_PATH, FEATURE_COLUMNS, build_dataset
from src.model import build_deepquery_ann

MODEL_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "deepquery_model.keras")

def preprocess_features(df: pd.DataFrame, scaler, fit_scaler: bool = False):
    """Applies log-transformation to skewed features and scales using StandardScaler."""
    X = df[FEATURE_COLUMNS].copy()
    skewed_cols = ['query_length', 'estimated_cost', 'estimated_rows', 'execution_time_ms']
    for col in skewed_cols:
        X[col] = np.log1p(X[col])

    if fit_scaler:
        X_scaled = scaler.fit_transform(X)
    else:
        X_scaled = scaler.transform(X)

    return X_scaled

def train_model(dataset_path=DATASET_PATH, scaler_path=SCALER_PATH, model_save_path=MODEL_PATH, epochs=150, batch_size=8):
    """Trains the DeepQuery ANN model and saves the trained weights."""
    if not os.path.exists(dataset_path) or not os.path.exists(scaler_path):
        print("[Train] Dataset or Scaler missing. Generating benchmark dataset first...")
        build_dataset()

    df = pd.DataFrame(pd.read_csv(dataset_path))
    scaler = joblib.load(scaler_path)

    X = preprocess_features(df, scaler, fit_scaler=False)
    y = df['performance_score'].values

    # Train / Validation Split
    X_train, X_val, y_train, y_val = train_test_split(X, y, test_size=0.2, random_state=42)

    print(f"[Train] Training ANN on {len(X_train)} samples, validating on {len(X_val)} samples...")

    model = build_deepquery_ann(input_dim=len(FEATURE_COLUMNS))

    # Callbacks
    callbacks = [
        tf.keras.callbacks.EarlyStopping(
            monitor='val_loss',
            patience=25,
            restore_best_weights=True,
            verbose=1
        ),
        tf.keras.callbacks.ReduceLROnPlateau(
            monitor='val_loss',
            factor=0.5,
            patience=10,
            min_lr=1e-5,
            verbose=1
        )
    ]

    history = model.fit(
        X_train, y_train,
        validation_data=(X_val, y_val),
        epochs=epochs,
        batch_size=batch_size,
        callbacks=callbacks,
        verbose=1
    )

    # Evaluation
    val_preds = model.predict(X_val).flatten()
    rmse = np.sqrt(mean_squared_error(y_val, val_preds))
    mae = mean_absolute_error(y_val, val_preds)
    r2 = r2_score(y_val, val_preds)

    print("\n================ Model Evaluation Results ================")
    print(f" Root Mean Squared Error (RMSE): {rmse:.4f}")
    print(f" Mean Absolute Error (MAE):     {mae:.4f}")
    print(f" R-Squared Score (R²):           {r2:.4f}")
    print("==========================================================\n")

    model.save(model_save_path)
    print(f"[Train] Model saved successfully to {model_save_path}")
    return model, history

if __name__ == "__main__":
    train_model()
