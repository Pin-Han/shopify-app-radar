"""
analysis/keywords.py — 從評論文字提取關鍵字

策略：
  - 正向關鍵字：來自 4★ / 5★ 評論的高頻名詞片語
  - 負向關鍵字：來自 1★ / 2★ 評論的高頻名詞片語
  - 使用簡單的停用詞過濾 + 頻率統計（不需要 ML 套件）
  - 也支援帶 spacy/NLTK 的更精準版本（可選裝）
"""

import re
from collections import Counter
from typing import Optional

# ─── 停用詞（英文常見詞 + App 評論常見但無意義的詞）──────────────────────────
STOPWORDS = {
    "i", "me", "my", "myself", "we", "our", "ours", "ourselves", "you", "your",
    "yours", "yourself", "yourselves", "he", "him", "his", "himself", "she",
    "her", "hers", "herself", "it", "its", "itself", "they", "them", "their",
    "theirs", "themselves", "what", "which", "who", "whom", "this", "that",
    "these", "those", "am", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "having", "do", "does", "did", "doing", "a", "an",
    "the", "and", "but", "if", "or", "because", "as", "until", "while", "of",
    "at", "by", "for", "with", "about", "against", "between", "into", "through",
    "during", "before", "after", "above", "below", "to", "from", "up", "down",
    "in", "out", "on", "off", "over", "under", "again", "further", "then",
    "once", "here", "there", "when", "where", "why", "how", "all", "both",
    "each", "few", "more", "most", "other", "some", "such", "no", "nor", "not",
    "only", "own", "same", "so", "than", "too", "very", "s", "t", "can", "will",
    "just", "don", "should", "now", "d", "ll", "m", "o", "re", "ve", "y", "ain",
    "aren", "couldn", "didn", "doesn", "hadn", "hasn", "haven", "isn", "ma",
    "mightn", "mustn", "needn", "shan", "shouldn", "wasn", "weren", "won",
    "wouldn",
    # App 評論常見但低信息量的詞
    "app", "shopify", "store", "use", "using", "used", "great", "good", "really",
    "would", "also", "get", "got", "one", "two", "three", "like", "work", "works",
    "working", "make", "made", "well", "even", "much", "many", "time", "need",
    "want", "way", "thing", "things", "lot", "little", "still", "already",
    "ever", "never", "always", "us", "ve", "ll", "re", "didn", "doesn", "wasn",
    "couldn", "highly", "recommend", "recommend", "tried", "trying", "since",
    "without", "within", "though", "although", "however", "yet",
}


def extract_keywords(
    reviews: list[dict],
    rating_min: int = 1,
    rating_max: int = 5,
    top_n: int = 20,
    min_word_len: int = 3,
    bigrams: bool = True,
) -> list[tuple[str, int]]:
    """
    從評論列表提取高頻關鍵字。

    Args:
        reviews:      評論 list（每筆有 'rating' 和 'body' 欄位）
        rating_min:   只分析此星等以上（含）的評論
        rating_max:   只分析此星等以下（含）的評論
        top_n:        回傳前幾名
        min_word_len: 最短詞長度
        bigrams:      是否同時提取雙詞組合（bigrams）

    Returns:
        list of (keyword, count) tuples，按頻率降序
    """
    texts = [
        r.get("body", "")
        for r in reviews
        if r.get("rating") is not None
        and rating_min <= int(r["rating"]) <= rating_max
        and r.get("body", "").strip()
    ]

    if not texts:
        return []

    counter: Counter = Counter()

    for text in texts:
        # 只保留英文字母和空格
        clean = re.sub(r"[^a-zA-Z\s]", " ", text.lower())
        words = [w for w in clean.split() if len(w) >= min_word_len and w not in STOPWORDS]

        # 單詞計數
        counter.update(words)

        # 雙詞組合
        if bigrams:
            for i in range(len(words) - 1):
                bigram = f"{words[i]} {words[i+1]}"
                # 雙詞組合兩個詞都不能是停用詞（已過濾），且總長度要夠
                if len(bigram) >= 7:
                    counter[bigram] += 1

    return counter.most_common(top_n)


def positive_keywords(reviews: list[dict], top_n: int = 20) -> list[tuple[str, int]]:
    """提取正向關鍵字（4★ + 5★）"""
    return extract_keywords(reviews, rating_min=4, rating_max=5, top_n=top_n)


def negative_keywords(reviews: list[dict], top_n: int = 20) -> list[tuple[str, int]]:
    """提取負向關鍵字（1★ + 2★）"""
    return extract_keywords(reviews, rating_min=1, rating_max=2, top_n=top_n)


def rating_distribution(reviews: list[dict]) -> dict[int, int]:
    """
    計算評論的星等分佈。

    Returns:
        {1: count, 2: count, 3: count, 4: count, 5: count}
    """
    dist = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
    for r in reviews:
        star = r.get("rating")
        if star and 1 <= int(star) <= 5:
            dist[int(star)] += 1
    return dist


def review_summary(reviews: list[dict]) -> dict:
    """
    回傳評論摘要統計。

    Returns:
        dict with total, avg_rating, rating_dist, positive_kw, negative_kw
    """
    if not reviews:
        return {
            "total": 0,
            "avg_rating": None,
            "rating_dist": {1: 0, 2: 0, 3: 0, 4: 0, 5: 0},
            "positive_kw": [],
            "negative_kw": [],
        }

    valid = [r for r in reviews if r.get("rating") is not None]
    avg = round(sum(int(r["rating"]) for r in valid) / len(valid), 2) if valid else None

    return {
        "total":        len(reviews),
        "avg_rating":   avg,
        "rating_dist":  rating_distribution(reviews),
        "positive_kw":  positive_keywords(reviews, top_n=15),
        "negative_kw":  negative_keywords(reviews, top_n=15),
    }


def keywords_to_dataframe(kw_list: list[tuple[str, int]]):
    """將關鍵字列表轉成 pandas DataFrame（給 dashboard 用）"""
    try:
        import pandas as pd
        return pd.DataFrame(kw_list, columns=["keyword", "count"])
    except ImportError:
        return kw_list
