"""
Local Civic Complaint Classifier & Human-Friendly Response Generator.

Trained on the 2,000-row Fixora civic complaints dataset
(`backend/app/ml/data/complaints_with_replies.json`) using scikit-learn
(TF-IDF word + character n-grams + neural MLPClassifier) with zero external APIs.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Optional

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import FeatureUnion

ML_DIR = Path(__file__).resolve().parent
DATA_PATH = ML_DIR / "data" / "complaints_with_replies.json"
ARTIFACTS_DIR = ML_DIR / "artifacts"
COMPLAINT_MODEL_PATH = ARTIFACTS_DIR / "complaint_classifier.joblib"
COMPLAINT_META_PATH = ARTIFACTS_DIR / "complaint_meta.json"

# Natural citizen paraphrases per category so the model generalizes beyond the
# 16 fixed dataset templates to everyday conversational English.
CATEGORY_PARAPHRASES: dict[str, list[str]] = {
    "Damaged road surface": [
        "road surface is broken and damaged",
        "the asphalt on our street is peeling off",
        "during rainy season road gets damaged",
        "badly damaged road needs resurfacing",
        "road is full of ruts and uneven surface",
    ],
    "Pothole causing traffic issues": [
        "big pothole causing traffic jam",
        "potholes slowing down vehicles and causing congestion",
        "during raining season road get damage and potholes form",
        "road potholes related issue blocking traffic",
        "deep pothole on main road dangerous for bikes and cars",
    ],
    "Pothole near bus stop": [
        "pothole right next to the bus stop",
        "broken road near bus stand passengers are struggling",
        "waterlogged pothole at bus stop",
        "pothole where buses stop",
    ],
    "Cracked road": [
        "multiple cracks on the road",
        "road has developed deep cracks",
        "street pavement is cracking apart",
        "wide fissures on the road surface",
    ],
    "Transformer fault": [
        "transformer is sparking and making noise",
        "distribution transformer issue in our area",
        "transformer blew up or caught fire",
        "transformer fault causing power fluctuation",
    ],
    "Power outage": [
        "no electricity in our area",
        "power cut since morning",
        "frequent power outage and blackouts",
        "current has gone for hours",
        "electricity supply is down",
    ],
    "Damaged electric pole": [
        "electric pole is leaning and damaged",
        "broken electricity pole with hanging wires",
        "utility pole hit by vehicle and tilted",
        "damaged power pole is dangerous",
    ],
    "Street light failure": [
        "street lights are not working",
        "area is completely dark at night streetlamp broken",
        "road lights have been off for days",
        "street light failure making road unsafe",
    ],
    "No water supply": [
        "no water coming in the tap",
        "water supply has stopped for days",
        "no drinking water in our street",
        "dry taps no municipal water supply",
    ],
    "Burst pipe / flooding": [
        "water pipe burst and flooding the street",
        "broken main water pipe gushing water",
        "street flooded due to burst pipeline",
        "major pipe burst wasting water on road",
    ],
    "Water contamination": [
        "dirty and smelly water from tap",
        "contaminated drinking water mixed with sewage",
        "muddy brown water supply",
        "water looks polluted and unsafe to drink",
    ],
    "Water leakage": [
        "continuous water leakage from pipeline",
        "water leaking on the road from valve",
        "underground pipe leak wasting water",
        "water dripping and pooling near meter",
    ],
    "Scattered waste": [
        "garbage scattered all over the road",
        "trash and litter spread across the street",
        "stray animals scattering waste on road",
        "loose waste lying around the footpath",
    ],
    "Illegal dumping": [
        "someone dumping construction debris and trash illegally",
        "illegal garbage dumping in vacant plot",
        "people throwing waste bags on roadside",
        "unauthorized waste dumping spot",
    ],
    "Overflowing dustbin": [
        "public dustbin is overflowing",
        "garbage bin is full and spilling onto street",
        "community waste bin hasn't been emptied",
        "overflowing trash bin causing bad smell",
    ],
    "Missed garbage collection": [
        "garbage van did not come for collection",
        "door to door waste pickup missed for days",
        "trash not collected from our street",
        "sanitation workers missed garbage pickup",
    ],
}

# Clean, conversational action & safety guidance distilled from the dataset replies.
CATEGORY_GUIDANCE: dict[str, dict[str, str]] = {
    "Damaged road surface": {
        "action": "the roads engineering team inspects the damaged stretch and schedules resurfacing or patching.",
        "safety": "Please drive carefully along that stretch until repairs are done.",
    },
    "Pothole causing traffic issues": {
        "action": "the roads crew inspects the pothole and carries out patching/filling to restore smooth traffic flow.",
        "safety": "Please slow down and watch out for two-wheelers near the pothole.",
    },
    "Pothole near bus stop": {
        "action": "the roads team repairs the pothole around the bus bay so commuters can board safely.",
        "safety": "Be careful stepping on and off buses until it is filled.",
    },
    "Cracked road": {
        "action": "the engineering team assesses the cracks and seals or resurfaces the affected section.",
        "safety": "Please ride or drive cautiously, especially if rainwater collects in the cracks.",
    },
    "Transformer fault": {
        "action": "a technical crew inspects the distribution transformer, checks load and fuses, and repairs or replaces faulty parts.",
        "safety": "Please stay well away from the transformer and keep children and vehicles at a safe distance.",
    },
    "Power outage": {
        "action": "the electrical maintenance team checks the feeder line and local distribution fault to restore power.",
        "safety": "Unplug sensitive appliances if voltage fluctuates when power returns.",
    },
    "Damaged electric pole": {
        "action": "an emergency line crew secures the damaged pole, isolates live wires if needed, and replaces or straightens it.",
        "safety": "Please stay clear of the pole and any hanging or downed wires.",
    },
    "Street light failure": {
        "action": "the street-lighting crew checks the lamp fixtures, wiring, and timer/feeder switch to restore lighting.",
        "safety": "Take extra care when walking or driving through the unlit stretch at night.",
    },
    "No water supply": {
        "action": "the water supply team checks valve operations, pump schedules, and line pressure in your area.",
        "safety": "Store essential drinking water safely until normal supply resumes.",
    },
    "Burst pipe / flooding": {
        "action": "an emergency plumbing crew isolates the damaged main, stops the flooding, and repairs or replaces the burst pipe.",
        "safety": "Avoid wading through flooded patches and watch out for slippery road surfaces.",
    },
    "Water contamination": {
        "action": "the water quality team collects samples, checks for cross-contamination or damaged lines, and flushes the supply.",
        "safety": "Please avoid drinking or cooking with the tap water until it runs clear and is declared safe.",
    },
    "Water leakage": {
        "action": "the maintenance crew locates the leaking joint or pipe and seals or replaces the faulty section.",
        "safety": "Watch out for slick pavement around the leak.",
    },
    "Scattered waste": {
        "action": "the sanitation sweeping crew clears the scattered litter and cleans the street stretch.",
        "safety": "Avoid stepping through loose waste; keep pets away from the pile.",
    },
    "Illegal dumping": {
        "action": "the sanitation team clears the dumped waste and flags the spot for monitoring to prevent repeat dumping.",
        "safety": "If you notice hazardous or burning waste, keep clear and note that in your report.",
    },
    "Overflowing dustbin": {
        "action": "the collection crew empties the overflowing bin and sanitizes the surrounding area.",
        "safety": "Please avoid piling loose bags outside the bin if possible so stray animals don't scatter them.",
    },
    "Missed garbage collection": {
        "action": "the ward sanitation supervisor dispatches a collection vehicle to clear the backlog on your street.",
        "safety": "Keep wet and dry waste tied securely until pickup arrives.",
    },
}


class CivicComplaintClassifier:
    """Predicts civic complaint category, issue_type, department, and priority."""

    def __init__(self) -> None:
        self.vectorizer: Optional[FeatureUnion] = None
        self.classifier: Optional[LogisticRegression] = None
        self.classes: list[str] = []
        self.category_meta: dict[str, dict[str, Any]] = {}
        self.locations: list[str] = []

    def train(self, data_path: Path = DATA_PATH) -> dict[str, Any]:
        with open(data_path, "r", encoding="utf-8") as f:
            records: list[dict[str, Any]] = json.load(f)

        texts: list[str] = []
        labels: list[str] = []
        cat_meta: dict[str, dict[str, Any]] = {}
        locations: set[str] = set()

        for rec in records:
            q = str(rec["query"]).strip()
            cat = str(rec["category"]).strip()
            texts.append(q)
            labels.append(cat)
            if rec.get("location"):
                locations.add(str(rec["location"]).strip())
            if cat not in cat_meta:
                cat_meta[cat] = {
                    "issue_type": rec["issue_type"],
                    "department": rec["department"],
                    "priorities": set(),
                    "resolutions": set(),
                }
            cat_meta[cat]["priorities"].add(rec["priority"])
            cat_meta[cat]["resolutions"].add(rec["target_resolution"])

        # Add natural conversational paraphrases (weighted) so everyday phrasing generalizes
        # alongside the 2,000 structured dataset rows.
        for cat, phrases in CATEGORY_PARAPHRASES.items():
            for phrase in phrases:
                for _ in range(8):
                    texts.append(phrase)
                    labels.append(cat)

        # Normalize metadata sets into deterministic primary values.
        self.category_meta = {}
        for cat, meta in cat_meta.items():
            prios = sorted(meta["priorities"])
            # Prefer highest urgency among observed priorities for safety/clarity
            if "Critical" in prios:
                primary_prio = "Critical"
            elif "High" in prios:
                primary_prio = "High"
            else:
                primary_prio = prios[0] if prios else "Medium"

            resolutions = sorted(meta["resolutions"])
            self.category_meta[cat] = {
                "issue_type": meta["issue_type"],
                "department": meta["department"],
                "priority": primary_prio,
                "all_priorities": prios,
                "target_resolution": resolutions[0] if resolutions else "Within 48 hours",
                "all_resolutions": resolutions,
            }
        self.locations = sorted(locations)

        X_train, X_val, y_train, y_val = train_test_split(
            texts, labels, test_size=0.15, random_state=42, stratify=labels
        )

        self.vectorizer = FeatureUnion(
            [
                ("word", TfidfVectorizer(ngram_range=(1, 2), lowercase=True, sublinear_tf=True)),
                ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), lowercase=True, sublinear_tf=True)),
            ]
        )
        X_train_vec = self.vectorizer.fit_transform(X_train)
        X_val_vec = self.vectorizer.transform(X_val)

        self.classifier = LogisticRegression(
            C=8.0,
            max_iter=1000,
            random_state=42,
        )
        self.classifier.fit(X_train_vec, y_train)
        self.classes = list(self.classifier.classes_)

        val_preds = self.classifier.predict(X_val_vec)
        val_acc = float(accuracy_score(y_val, val_preds))

        return {
            "dataset_rows": len(records),
            "augmented_samples": len(texts),
            "num_categories": len(self.classes),
            "validation_accuracy": round(val_acc, 4),
            "locations": self.locations,
        }

    def save(self, artifacts_dir: Path = ARTIFACTS_DIR) -> None:
        artifacts_dir.mkdir(parents=True, exist_ok=True)
        joblib.dump(
            {
                "vectorizer": self.vectorizer,
                "classifier": self.classifier,
                "classes": self.classes,
            },
            artifacts_dir / "complaint_classifier.joblib",
        )
        with open(artifacts_dir / "complaint_meta.json", "w", encoding="utf-8") as f:
            json.dump(
                {
                    "classes": self.classes,
                    "category_meta": self.category_meta,
                    "locations": self.locations,
                },
                f,
                indent=2,
            )

    @classmethod
    def load(cls, artifacts_dir: Path = ARTIFACTS_DIR) -> Optional["CivicComplaintClassifier"]:
        model_file = artifacts_dir / "complaint_classifier.joblib"
        meta_file = artifacts_dir / "complaint_meta.json"
        if not model_file.exists() or not meta_file.exists():
            return None
        bundle = joblib.load(model_file)
        with open(meta_file, "r", encoding="utf-8") as f:
            meta = json.load(f)
        obj = cls()
        obj.vectorizer = bundle["vectorizer"]
        obj.classifier = bundle["classifier"]
        obj.classes = bundle["classes"]
        obj.category_meta = meta.get("category_meta", {})
        obj.locations = meta.get("locations", [])
        return obj

    def extract_location(self, text: str) -> Optional[str]:
        low = text.lower()
        for loc in self.locations:
            if re.search(rf"\b{re.escape(loc.lower())}\b", low):
                return loc
        return None

    def predict(self, text: str) -> dict[str, Any]:
        if self.vectorizer is None or self.classifier is None:
            raise RuntimeError("CivicComplaintClassifier is not trained or loaded.")
        vec = self.vectorizer.transform([text])
        probs = self.classifier.predict_proba(vec)[0]
        best_idx = int(np.argmax(probs))
        category = self.classes[best_idx]
        confidence = float(probs[best_idx])
        meta = self.category_meta.get(category, {})
        location = self.extract_location(text)
        return {
            "category": category,
            "confidence": confidence,
            "issue_type": meta.get("issue_type", "general"),
            "department": meta.get("department", "General Services"),
            "priority": meta.get("priority", "Medium"),
            "target_resolution": meta.get("target_resolution", "Within 48 hours"),
            "location": location,
        }

    def format_human_reply(self, prediction: dict[str, Any]) -> str:
        category = prediction["category"]
        dept = prediction["department"]
        prio = prediction["priority"]
        sla = prediction["target_resolution"]
        loc = prediction.get("location")
        guidance = CATEGORY_GUIDANCE.get(
            category,
            {
                "action": "the assigned civic team reviews the report and dispatches a field crew.",
                "safety": "Please stay safe if there is any immediate hazard nearby.",
            },
        )

        where = f" in **{loc}**" if loc else ""
        lines = [
            f"Got it — that sounds like a **{category}** issue{where}.",
            "",
            f"- **Routed Department:** {dept}",
            f"- **Typical Priority & Target Resolution:** {prio} ({sla.lower()})",
            f"- **What happens next:** Usually, {guidance['action']}",
        ]
        if guidance.get("safety"):
            lines.append(f"- **Quick note:** {guidance['safety']}")

        lines.append("")
        if loc:
            lines.append(
                f"To log this officially and track updates, head to **Feedback → Submit Feedback**, "
                f"select **{loc}**, and attach a photo if you have one. You can also check the **Map** to see if neighbors already reported it!"
            )
        else:
            lines.append(
                "To log this officially and track updates, go to **Feedback → Submit Feedback**, "
                "include your exact street/landmark (or pin it on the **Map**), and attach a photo if you have one."
            )
        return "\n".join(lines)
