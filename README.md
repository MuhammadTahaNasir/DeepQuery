# DeepQuery | AI SQL Intelligence & Recommendation Console

> An Artificial Intelligence-driven database query optimization framework that predicts SQL execution efficiency, ranks candidate query formulations, and delivers Explainable AI (XAI) diagnostic insights using a 4-Layer Deep Artificial Neural Network (ANN) trained on structured relational benchmark data.

---

## 🌟 Executive Summary

Modern Relational Database Management Systems (RDBMS) can execute a single logical data retrieval task using multiple syntactically valid SQL query formulations. However, their execution efficiency varies significantly based on **CPU consumption, memory footprint, B-Tree index utilization, and execution plan cost**.

Traditional query optimization relies on static heuristic rules or database administrators' manual inspection. **DeepQuery** automates query recommendation by parsing SQL Abstract Syntax Trees (AST) and dynamic DBMS execution statistics into a **14-Dimensional Feature Vector Matrix**, which is evaluated by a trained **4-Layer Feedforward Multi-Layer Perceptron (MLP)**.

---

## 🚀 Key Features

- **Multi-Candidate Query Evaluation:** Input up to 8 candidate SQL formulations side-by-side to predict performance ranks before database execution.
- **Explainable AI (XAI) Diagnostics:** Provides automated warning badges (e.g., scalar functions in WHERE clauses, wildcard `SELECT *` penalties, full table scans) and performance green flags (index scan utilization, low memory footprint).
- **3-Tier Progressive Benchmark Suite:**
  1. **Tier 1 (Synthetic Baseline):** Initial synthetic workload featuring 10,000 customers and 25,000 orders for feature validation.
  2. **Tier 2 (DVD Rental Schema):** Normalized relational PostgreSQL sample database with 15 tables (`pagila.db`).
  3. **Tier 3 (TPC-H Decision Support):** Industry-standard analytical decision support benchmark with 20,000+ orders and lineitems (`tpch.db`).
- **Interactive AI SQL Intelligence Console:** Modern Light Theme developer dashboard featuring SVG circular score ring gauges, side-by-side performance bar charts, collapsible sidebar navigation, and floating toast notifications.

---

## 🧠 Neural Network Architecture

DeepQuery utilizes a **4-Layer Sequential Artificial Neural Network (ANN / MLP)** built with TensorFlow/Keras:

```
Input (14-D Feature Vector)
  │
  ├─► Layer 1: Dense(128, He Uniform Init, L2 Reg λ=0.001) + BatchNorm + ReLU + Dropout(0.3)
  ├─► Layer 2: Dense(64, He Uniform Init, L2 Reg λ=0.001) + BatchNorm + ReLU + Dropout(0.2)
  ├─► Layer 3: Dense(32, LeakyReLU α=0.1)
  └─► Output Layer: Dense(1, Sigmoid) ──► y ∈ [5.0, 99.0] Predicted Performance Score
```

### Model Performance Metrics
- **R² Accuracy Score:** `0.4256`
- **Mean Absolute Error (MAE):** `0.1127`
- **Root Mean Squared Error (RMSE):** `0.1659`
- **Optimization:** Adam Optimizer (`lr = 0.001`), MSE Loss Function

---

## 📊 14-Dimensional Feature Matrix

Every candidate SQL query is transformed into a normalized 14-dimensional vector:

| Feature Name | Feature Type | Engine Source | Preprocessing & Transformation |
| :--- | :--- | :--- | :--- |
| `query_length` | Numeric | Textual AST | $\log(1+x)$ + Z-Score Standardized |
| `num_tables` | Integer | SQL AST Parser | Z-Score Standardized |
| `num_joins` | Integer | SQL AST Parser | Z-Score Standardized |
| `num_where_conditions` | Integer | SQL AST Parser | Z-Score Standardized |
| `has_select_star` | Binary $[0,1]$ | AST Payload Analyzer | Direct Penalty Flag |
| `func_in_where` | Binary $[0,1]$ | AST Scalar Inspector | Direct Index Bypass Flag |
| `estimated_cost` | Numeric | EXPLAIN QUERY PLAN | $\log(1+x)$ + Z-Score Standardized |
| `index_scan_ratio` | Numeric $[0,1]$ | Plan Graph Analyzer | Direct Pass-Through |
| `execution_time_ms` | Numeric | DBMS Profiler Engine | $\log(1+x)$ + Z-Score Standardized |

---

## 💻 Installation & Quickstart

### Prerequisites
- Python 3.10+ (Tested on Python 3.13)
- `pip` package manager

### 1. Clone & Install Dependencies
```bash
git clone https://github.com/your-username/DeepQuery.git
cd DeepQuery
pip install -r requirements.txt
```

### 2. Run Master Launcher
Execute the unified master setup script:
```bash
python run_demo.py
```
*`run_demo.py` automatically initializes the 3-tier benchmark databases, verifies dataset features, loads pre-trained model artifacts, and launches the Flask web server.*

### 3. Access Web Dashboard
Open your browser at:
```
http://127.0.0.1:5000
```

---

## 📂 Repository Structure

```
Project-DB/
├── app.py                      # Flask REST API server (/api/analyze)
├── run_demo.py                 # Master launcher script
├── deepquery_model.keras       # Trained 4-Layer ANN Keras model artifact
├── scaler.pkl                  # Fitted StandardScaler artifact
├── requirements.txt            # Python dependencies
├── src/
│   ├── benchmark_db.py         # 3-tier database generator (Synthetic, Pagila, TPC-H)
│   ├── dataset_generator.py   # AST feature extraction & dataset profiling
│   └── train.py                # Keras 4-layer ANN model training script
├── templates/
│   └── index.html              # AI SQL Intelligence Console single-page web dashboard
├── benchmark.db                # Tier 1: Synthetic baseline database
├── pagila.db                   # Tier 2: Relational DVD rental database
└── tpch.db                     # Tier 3: TPC-H analytical decision support database
```

---

## 📜 License

Distributed under the MIT License. See `LICENSE` for more information.
