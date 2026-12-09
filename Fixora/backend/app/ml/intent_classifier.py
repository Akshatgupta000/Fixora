"""PyTorch neural intent classifier and semantic embedder for Fixora's local chatbot."""

from __future__ import annotations

import json
import math
import os
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np

from app.core.logging import logger

ML_DIR = Path(__file__).resolve().parent
INTENTS_PATH = ML_DIR / "intents.json"
ARTIFACTS_DIR = ML_DIR / "artifacts"
MODEL_PATH = ARTIFACTS_DIR / "intent_model.pt"
META_PATH = ARTIFACTS_DIR / "intent_meta.json"
DEFAULT_EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


@dataclass
class IntentPrediction:
    tag: str
    confidence: float
    backend: str


class LocalEmbedder:
    """Produces normalized text embeddings using SentenceTransformers when available,
    falling back to deterministic character-ngram hashing if offline/uninstalled.
    """

    def __init__(self, model_name: str = DEFAULT_EMBEDDING_MODEL) -> None:
        self.model_name = model_name
        self._st_model = None
        self._st_attempted = False
        self.fallback_dim = 256

    def _load_st(self) -> None:
        if self._st_attempted:
            return
        self._st_attempted = True
        if os.environ.get("FIXORA_DISABLE_HF_DOWNLOAD", "").lower() in ("1", "true", "yes"):
            return
        try:
            from sentence_transformers import SentenceTransformer

            self._st_model = SentenceTransformer(self.model_name, device="cpu")
            logger.info("Loaded SentenceTransformer model: %s", self.model_name)
        except Exception as exc:
            logger.warning("SentenceTransformer unavailable (%s); using hashed n-gram embedder.", exc)
            self._st_model = None

    def _hash_embed(self, texts: list[str]) -> np.ndarray:
        """Deterministic L2-normalized word + character 3-gram feature hashing."""
        mat = np.zeros((len(texts), self.fallback_dim), dtype=np.float32)
        for row_idx, raw in enumerate(texts):
            cleaned = f" {raw.lower().strip()} "
            tokens = cleaned.split()
            for tok in tokens:
                h = zlib.crc32(f"w:{tok}".encode("utf-8")) % self.fallback_dim
                mat[row_idx, h] += 1.5
            for i in range(max(0, len(cleaned) - 2)):
                gram = cleaned[i : i + 3]
                h = zlib.crc32(f"c:{gram}".encode("utf-8")) % self.fallback_dim
                mat[row_idx, h] += 1.0
            norm = float(np.linalg.norm(mat[row_idx]))
            if norm > 0.0:
                mat[row_idx] /= norm
        return mat

    def encode(self, texts: list[str]) -> tuple[np.ndarray, str]:
        self._load_st()
        if self._st_model is not None:
            emb = self._st_model.encode(texts, normalize_embeddings=True, convert_to_numpy=True)
            return emb.astype(np.float32), "sentence-transformers"
        return self._hash_embed(texts), "hashed-ngram"


def _build_mlp(input_dim: int, num_classes: int):
    import torch.nn as nn

    return nn.Sequential(
        nn.Linear(input_dim, 128),
        nn.ReLU(),
        nn.Dropout(0.2),
        nn.Linear(128, 64),
        nn.ReLU(),
        nn.Linear(64, num_classes),
    )


class LocalIntentClassifier:
    """PyTorch MLP classifier over text embeddings with automatic checkpoint loading/training."""

    def __init__(self, intents_path: Path = INTENTS_PATH) -> None:
        self.intents_path = intents_path
        self.embedder = LocalEmbedder()
        self.labels: list[str] = []
        self.model = None
        self._sklearn_mlp = None
        self.backend_name: str = "uninitialized"
        self.input_dim: int = 0
        self._centroid_matrix: Optional[np.ndarray] = None

    def load_intents(self) -> tuple[list[str], list[str]]:
        data = json.loads(self.intents_path.read_text(encoding="utf-8"))
        texts: list[str] = []
        tags: list[str] = []
        for item in data.get("intents", []):
            tag = item["tag"]
            for pattern in item.get("patterns", []):
                texts.append(pattern)
                tags.append(tag)
        return texts, tags

    def train(self, epochs: int = 120, lr: float = 3e-3, save: bool = True) -> dict[str, float | int | str]:
        texts, tags = self.load_intents()
        unique_labels = sorted(set(tags))
        label_to_idx = {label: i for i, label in enumerate(unique_labels)}
        y_indices = [label_to_idx[t] for t in tags]

        embeddings, emb_backend = self.embedder.encode(texts)
        self.labels = unique_labels
        self.input_dim = int(embeddings.shape[1])
        self.backend_name = f"pytorch-mlp+{emb_backend}"

        try:
            import torch
            import torch.nn as nn

            torch.manual_seed(42)
            x_tensor = torch.tensor(embeddings, dtype=torch.float32)
            y_tensor = torch.tensor(y_indices, dtype=torch.long)

            model = _build_mlp(self.input_dim, len(unique_labels))
            optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-2)
            criterion = nn.CrossEntropyLoss()

            model.train()
            final_loss = 0.0
            for _ in range(epochs):
                optimizer.zero_grad()
                logits = model(x_tensor)
                loss = criterion(logits, y_tensor)
                loss.backward()
                optimizer.step()
                final_loss = float(loss.item())

            model.eval()
            with torch.no_grad():
                preds = model(x_tensor).argmax(dim=1)
                acc = float((preds == y_tensor).float().mean().item())

            self.model = model
            if save:
                ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
                torch.save(model.state_dict(), MODEL_PATH)
                META_PATH.write_text(
                    json.dumps(
                        {
                            "labels": self.labels,
                            "input_dim": self.input_dim,
                            "emb_backend": emb_backend,
                            "embedding_model": self.embedder.model_name,
                        },
                        indent=2,
                    ),
                    encoding="utf-8",
                )
            return {
                "samples": len(texts),
                "classes": len(unique_labels),
                "accuracy": round(acc, 4),
                "loss": round(final_loss, 4),
                "backend": self.backend_name,
            }
        except ImportError:
            # scikit-learn MLPClassifier neural network fallback when PyTorch is not installed
            from sklearn.neural_network import MLPClassifier

            clf = MLPClassifier(
                hidden_layer_sizes=(128, 64),
                activation="relu",
                max_iter=400,
                random_state=42,
            )
            clf.fit(embeddings, y_indices)
            acc = float(clf.score(embeddings, y_indices))
            self._sklearn_mlp = clf
            self.backend_name = f"sklearn-mlp+{emb_backend}"
            if save:
                import joblib

                ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
                joblib.dump(clf, ARTIFACTS_DIR / "sklearn_intent_mlp.joblib")
                META_PATH.write_text(
                    json.dumps(
                        {
                            "labels": self.labels,
                            "input_dim": self.input_dim,
                            "emb_backend": emb_backend,
                            "model_type": "sklearn-mlp",
                        },
                        indent=2,
                    ),
                    encoding="utf-8",
                )
            return {
                "samples": len(texts),
                "classes": len(unique_labels),
                "accuracy": round(acc, 4),
                "loss": round(float(getattr(clf, "loss_", 0.0)), 4),
                "backend": self.backend_name,
            }

    def ensure_loaded(self) -> None:
        if self.model is not None or self._sklearn_mlp is not None or self._centroid_matrix is not None:
            return
        if META_PATH.exists():
            try:
                meta = json.loads(META_PATH.read_text(encoding="utf-8"))
                self.labels = meta["labels"]
                self.input_dim = int(meta["input_dim"])
                expected_emb_backend = meta.get("emb_backend", "sentence-transformers")
                test_vec, actual_emb_backend = self.embedder.encode(["ping"])
                if int(test_vec.shape[1]) == self.input_dim and actual_emb_backend == expected_emb_backend:
                    if meta.get("model_type") == "sklearn-mlp" and (ARTIFACTS_DIR / "sklearn_intent_mlp.joblib").exists():
                        import joblib

                        self._sklearn_mlp = joblib.load(ARTIFACTS_DIR / "sklearn_intent_mlp.joblib")
                        self.backend_name = f"sklearn-mlp+{actual_emb_backend}"
                        return
                    if MODEL_PATH.exists():
                        import torch

                        model = _build_mlp(self.input_dim, len(self.labels))
                        model.load_state_dict(torch.load(MODEL_PATH, map_location="cpu", weights_only=True))
                        model.eval()
                        self.model = model
                        self.backend_name = f"pytorch-mlp+{actual_emb_backend}"
                        return
            except Exception as exc:
                logger.warning("Could not load saved intent checkpoint (%s); retraining.", exc)
        self.train(save=False)

    def predict(self, text: str) -> IntentPrediction:
        self.ensure_loaded()
        vec, _ = self.embedder.encode([text])
        if self.model is not None:
            import torch

            with torch.no_grad():
                logits = self.model(torch.tensor(vec, dtype=torch.float32))
                probs = torch.softmax(logits, dim=1).squeeze(0)
                conf, idx = torch.max(probs, dim=0)
                return IntentPrediction(
                    tag=self.labels[int(idx.item())],
                    confidence=round(float(conf.item()), 4),
                    backend=self.backend_name,
                )

        if self._sklearn_mlp is not None:
            probs = self._sklearn_mlp.predict_proba(vec)[0]
            best_idx = int(np.argmax(probs))
            return IntentPrediction(
                tag=self.labels[best_idx],
                confidence=round(float(probs[best_idx]), 4),
                backend=self.backend_name,
            )

        assert self._centroid_matrix is not None
        scores = (vec @ self._centroid_matrix.T).squeeze(0)
        best_idx = int(np.argmax(scores))
        # Softmax-like normalization for confidence
        exp_scores = np.exp(scores - np.max(scores))
        conf = float(exp_scores[best_idx] / np.sum(exp_scores))
        if math.isnan(conf):
            conf = 0.0
        return IntentPrediction(
            tag=self.labels[best_idx],
            confidence=round(conf, 4),
            backend=self.backend_name,
        )
