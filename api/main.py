import time
import hashlib
import re
import os
import random
import psutil
import joblib
import numpy as np
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from train import run_training_pipeline

app = FastAPI(root_path="/api", title="ShopFast AI Recommender API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

MODEL_PATH = "/app/recommender_model.joblib"
artifact = joblib.load(MODEL_PATH)

CACHE_STORE = {}
CACHE_TTL_SECONDS = 900

REQ_COUNTER = Counter("recommender_requests_total", "Total de solicitudes de recomendacion", ["source", "status"])
LATENCY_HIST = Histogram("recommender_latency_seconds", "Latencia de inferencia End-to-End", buckets=[0.005, 0.01, 0.025, 0.05, 0.1, 0.15, 0.2, 0.4])
RAM_GAUGE = Gauge("recommender_memory_usage_bytes", "Memoria RAM usada por el contenedor API")

def pseudonymize(user_id: str) -> str:
    return hashlib.sha256(f"{user_id}:{artifact['salt']}".encode()).hexdigest()[:16]

@app.get("/health")
def health():
    RAM_GAUGE.set(psutil.Process(os.getpid()).memory_info().rss)
    return {"status": "healthy", "model_version": artifact["version"], "metrics": artifact["metrics"]}

@app.get("/metrics")
def metrics():
    RAM_GAUGE.set(psutil.Process(os.getpid()).memory_info().rss)
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.get("/v1/training-info")
def training_info():
    return {
        "model_version": artifact.get("version", "v1.0.0-hybrid"),
        "trained_at": artifact.get("trained_at", "2026-12-01 UTC"),
        "metrics": artifact["metrics"],
        "synthetic_dataset_sample": artifact.get("sample_dataset", [])
    }

@app.post("/v1/retrain")
def retrain_model():
    global artifact, CACHE_STORE
    new_seed = random.randint(10, 999)
    artifact = run_training_pipeline(seed=new_seed)
    CACHE_STORE.clear()
    return {
        "status": "retrained",
        "model_version": artifact["version"],
        "trained_at": artifact["trained_at"],
        "metrics": artifact["metrics"],
        "synthetic_dataset_sample": artifact["sample_dataset"]
    }

@app.get("/v1/recommendations")
def get_recommendations(
    userId: str = Query(..., description="ID del sujeto en sistema"),
    productId: str = Query(None, description="ID del item semilla"),
    top_n: int = Query(4, ge=1, le=8)
):
    start_time = time.perf_counter()

    if not re.match(r"^[a-zA-Z0-9_-]{1,50}$", userId):
        REQ_COUNTER.labels(source="guardrail_blocked", status="400").inc()
        raise HTTPException(status_code=400, detail="Guardrail bloqueado: userId contiene caracteres inválidos.")
    if productId and not re.match(r"^[a-zA-Z0-9_-]{1,20}$", productId):
        REQ_COUNTER.labels(source="guardrail_blocked", status="400").inc()
        raise HTTPException(status_code=400, detail="Guardrail bloqueado: productId inválido.")

    user_hash = pseudonymize(userId)
    cache_key = f"{user_hash}:{productId or 'home'}:{top_n}"

    now = time.time()
    if cache_key in CACHE_STORE:
        entry = CACHE_STORE[cache_key]
        if now - entry["timestamp"] < CACHE_TTL_SECONDS:
            elapsed = time.perf_counter() - start_time
            LATENCY_HIST.observe(elapsed)
            REQ_COUNTER.labels(source="cache_hit", status="200").inc()
            return {
                "user_hash": user_hash,
                "source": "CACHE_HIT (DynamoDB/Redis Pattern)",
                "model_version": artifact["version"],
                "latency_ms": round(elapsed * 1000, 2),
                "recommendations": entry["data"]
            }

    products_map = {p["product_id"]: p for p in artifact["products"]}
    product_ids = [p["product_id"] for p in artifact["products"]]
    content_sim = artifact["content_sim"]
    user_item = artifact["user_item_matrix"]
    popularity = artifact["popularity"]

    is_cold_start = user_hash not in user_item.index
    scores = np.zeros(len(product_ids))

    if not is_cold_start:
        user_vec = user_item.loc[user_hash].values.astype(float)
        if user_vec.max() > 0:
            user_vec = user_vec / user_vec.max()
        collab_scores = user_vec @ content_sim
        scores += 0.65 * collab_scores
        source_label = "MODEL_INFERENCE (Hybrid Two-Tower)"
    else:
        source_label = "FALLBACK_PROVIDER (Cold-Start Popularity)"

    if productId and productId in product_ids:
        idx = product_ids.index(productId)
        scores += 0.35 * content_sim[idx]
        if is_cold_start:
            source_label = "HYBRID_CONTENT_FALLBACK (Item-to-Item + Popularity)"

    if is_cold_start and not productId:
        ranked_ids = popularity
    else:
        ranked_indices = np.argsort(scores)[::-1]
        ranked_ids = [product_ids[i] for i in ranked_indices]

    final_recs = []
    for pid in ranked_ids:
        if pid == productId:
            continue
        prod = products_map[pid]
        if not prod["in_stock"]:
            continue
        final_recs.append({
            "product_id": prod["product_id"],
            "title": prod["title"],
            "category": prod["category"],
            "match_score": round(float(scores[product_ids.index(pid)]) * 100, 1) if scores.max() > 0 else 85.0
        })
        if len(final_recs) >= top_n:
            break

    CACHE_STORE[cache_key] = {"timestamp": now, "data": final_recs}

    elapsed = time.perf_counter() - start_time
    LATENCY_HIST.observe(elapsed)
    REQ_COUNTER.labels(source="model_inference" if not is_cold_start else "fallback", status="200").inc()

    return {
        "user_hash": user_hash,
        "source": source_label,
        "model_version": artifact["version"],
        "latency_ms": round(elapsed * 1000, 2),
        "recommendations": final_recs
    }
