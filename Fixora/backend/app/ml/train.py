"""Train and save Fixora's local PyTorch intent classifier."""

from app.ml.intent_classifier import LocalIntentClassifier


def main() -> None:
    classifier = LocalIntentClassifier()
    metrics = classifier.train(epochs=150, lr=3e-3, save=True)
    print("Training complete:", metrics)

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
    print("\nSample predictions:")
    for q in sample_queries:
        pred = classifier.predict(q)
        print(f"  {q!r:38s} -> {pred.tag:22s} (conf={pred.confidence:.3f}, {pred.backend})")


if __name__ == "__main__":
    main()
