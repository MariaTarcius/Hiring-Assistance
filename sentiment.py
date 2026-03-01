from typing import Literal, Tuple

import nltk
from nltk.sentiment import SentimentIntensityAnalyzer


_analyzer: SentimentIntensityAnalyzer | None = None


def _get_analyzer() -> SentimentIntensityAnalyzer:
    """
    Lazy-initialize the NLTK VADER sentiment analyzer.
    Downloads the lexicon on first use if needed.
    """
    global _analyzer
    if _analyzer is None:
        try:
            nltk.data.find("sentiment/vader_lexicon.zip")
        except LookupError:
            nltk.download("vader_lexicon")
        _analyzer = SentimentIntensityAnalyzer()
    return _analyzer


SentimentLabel = Literal["positive", "neutral", "negative"]


def analyze_sentiment(text: str) -> Tuple[SentimentLabel, float]:
    """
    Analyze sentiment of a message using VADER.

    Returns (label, compound_score) where:
    - label: 'positive', 'neutral', or 'negative'
    - compound_score: float in [-1, 1]
    """
    if not text:
        return "neutral", 0.0

    analyzer = _get_analyzer()
    scores = analyzer.polarity_scores(text)
    compound = scores.get("compound", 0.0)

    if compound >= 0.3:
        label: SentimentLabel = "positive"
    elif compound <= -0.3:
        label = "negative"
    else:
        label = "neutral"

    return label, compound

