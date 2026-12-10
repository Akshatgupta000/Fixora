import os

os.environ.setdefault("FIXORA_DISABLE_HF_DOWNLOAD", "1")

from app.integrations.ai.factory import get_ai_provider
from app.integrations.ai.local_provider import LocalNLPProvider
from app.ml.complaint_model import CivicComplaintClassifier
from app.ml.intent_classifier import LocalIntentClassifier


def test_intent_classifier_trains_and_predicts():
    clf = LocalIntentClassifier()
    metrics = clf.train(save=False)
    assert metrics["samples"] >= 90
    assert metrics["classes"] == 12
    assert metrics["accuracy"] >= 0.9

    assert clf.predict("hello").tag == "greeting"
    assert clf.predict("what you offer").tag == "capabilities"
    assert clf.predict("Interactive Map & Voting").tag == "map_and_voting"
    assert clf.predict("how i can deal with civic issues").tag == "civic_guidance"
    assert clf.predict("show urgent issues").tag == "urgent_issues"
    assert clf.predict("how do i submit feedback").tag == "submit_feedback_help"


def test_local_provider_chat_and_analysis():
    provider = LocalNLPProvider()
    system_msg = (
        "CURRENT FEEDBACK DATABASE SUMMARY:\n"
        "- Total Feedback Reports: 3\n"
        "- Sentiment Distribution: 1 positive, 2 negative, 0 neutral\n"
        "- Urgency Distribution: 1 critical, 1 high, 1 medium, 0 low\n\n"
        "RECENT RELEVANT FEEDBACK SAMPLES:\n"
        '- "Broken water main on 5th Ave" (Location: Ward 2, Urgency: critical, Sentiment: negative) - View: /feedback/1'
    )

    hello_res = provider.chat([{"role": "system", "content": system_msg}, {"role": "user", "content": "hello"}])
    assert "3" in hello_res.content

    map_res = provider.chat([{"role": "system", "content": system_msg}, {"role": "user", "content": "Interactive Map & Voting"}])
    assert "Interactive Map" in map_res.content and "Community Voting" in map_res.content

    guidance_res = provider.chat([{"role": "system", "content": system_msg}, {"role": "user", "content": "how i can deal with civic issues"}])
    assert "Submit a clear report" in guidance_res.content

    urgent_res = provider.chat([{"role": "system", "content": system_msg}, {"role": "user", "content": "show urgent issues"}])
    assert "Broken water main on 5th Ave" in urgent_res.content

    analysis = provider.analyze_feedback("Huge pothole on Main St", "Dangerous road hazard near school")
    assert analysis.department in {"BBMP Roads", "Public Works"}
    assert analysis.is_fallback is False


def test_factory_selects_local_provider(monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setenv("AI_PROVIDER", "local")
    get_settings.cache_clear()
    try:
        provider = get_ai_provider()
        assert isinstance(provider, LocalNLPProvider)
    finally:
        get_settings.cache_clear()


def test_civic_complaint_classifier_and_human_replies():
    clf = CivicComplaintClassifier()
    metrics = clf.train()
    assert metrics["dataset_rows"] == 2000
    assert metrics["num_categories"] == 16
    assert metrics["validation_accuracy"] >= 0.95

    provider = LocalNLPProvider()
    pothole_res = provider.chat([
        {"role": "user", "content": "During raining season, road get damage and potholes form, thus requesting to solve the issue"}
    ])
    assert "BBMP Roads" in pothole_res.content
    assert "COMP_" not in pothole_res.content

    power_res = provider.chat([
        {"role": "user", "content": "Transformer issue reported at Yelahanka"}
    ])
    assert "BESCOM" in power_res.content
    assert "Yelahanka" in power_res.content
    assert "COMP_" not in power_res.content

    water_res = provider.chat([
        {"role": "user", "content": "no water coming in the tap in Indiranagar"}
    ])
    assert "BWSSB" in water_res.content
    assert "Indiranagar" in water_res.content
    assert "COMP_" not in water_res.content
