# -*- coding: utf-8 -*-
"""
Anlamsal eşleştirme: Ollama'nın embedding modeliyle CV-ilan benzerliği.
Anahtar kelime tutmasa bile anlamca yakın ilanları yakalar. Tamamen yerel/ücretsiz.
Gerekli model:  ollama pull nomic-embed-text
"""
import math
import requests


def get_embedding(text, cfg):
    """Metni vektöre çevir. Hata olursa None döner (sistem yine de çalışır)."""
    try:
        r = requests.post(
            f"{cfg.OLLAMA_URL}/api/embeddings",
            json={"model": cfg.EMBED_MODEL, "prompt": text[:2000]},
            timeout=60,
        )
        r.raise_for_status()
        emb = r.json().get("embedding")
        return emb if emb else None
    except Exception:
        return None


def cosine(a, b):
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def check_embed_model(cfg):
    """Embedding modeli kurulu mu?"""
    try:
        r = requests.get(f"{cfg.OLLAMA_URL}/api/tags", timeout=10)
        models = [m.get("name", "").split(":")[0] for m in r.json().get("models", [])]
        return cfg.EMBED_MODEL.split(":")[0] in models
    except Exception:
        return False
