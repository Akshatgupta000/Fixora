"""Train and save Fixora's local intent & civic complaint classifiers."""

from app.ml.complaint_model import CivicComplaintClassifier
from app.ml.intent_classifier import LocalIntentClassifier


def main() -> None:
    classifier = LocalIntentClassifier()
    metrics = classifier.train(epochs=150, lr=3e-3, save=True)
    print("Intent training complete:", metrics)

    complaint_clf = CivicComplaintClassifier()
    comp_metrics = complaint_clf.train()
    complaint_clf.save()
    print("Complaint training complete:", comp_metrics)

    sample_queries = [
        "hello",
        "what you offer",
        "show urgent issues",
        "how do citizens feel",
        "which department handles potholes",
        "how do i submit feedback",
        "give me an overview",
        "thanks bye",
    ]
    print("\nSample intent predictions:")
    for q in sample_queries:
        pred = classifier.predict(q)
        print(f"  {q!r:38s} -> {pred.tag:22s} (conf={pred.confidence:.3f}, {pred.backend})")

    sample_complaints = [
        "During raining season, road get damage and potholes form, thus requesting to solve the issue",
        "road potholes related issue",
        "Transformer issue reported at Yelahanka",
        "no water coming in the tap in Indiranagar",
        "street lights are not working near BTM Layout",
        "garbage not collected for 3 days in Koramangala",
    ]
    print("\nSample complaint predictions:")
    for q in sample_complaints:
        cp = complaint_clf.predict(q)
        print(
            f"  {q[:45]!r:47s} -> {cp['category']} | {cp['department']} | {cp['priority']} "
            f"(conf={cp['confidence']:.3f}, loc={cp['location']})"
        )


if __name__ == "__main__":
    main()
