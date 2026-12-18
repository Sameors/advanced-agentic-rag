import math

def recall_at_k(
    expected_ids: list[str],
    retrieved_ids: list[str],
    k: int,
) -> float:
    if k <= 0:
        raise ValueError("k must be a positive integer")
    if not expected_ids:
        raise ValueError("expected_ids must not be empty")
    expected_set = set(expected_ids)
    retrieved_set = set(retrieved_ids[:k])
    intersection = expected_set & retrieved_set
    return len(intersection) / len(expected_set) if expected_set else 0.0

def precision_at_k(expected_ids, retrieved_ids, k):
    if k <= 0:
        raise ValueError("k must be a positive integer")
    if not expected_ids:
        raise ValueError("expected_ids must not be empty")
    expected_set = set(expected_ids)
    retrieved_set = set(retrieved_ids[:k])
    intersection = expected_set & retrieved_set
    return len(intersection) / k if retrieved_set else 0.0

def reciprocal_rank_at_k(
    expected_ids: list[str],
    retrieved_ids: list[str],
    k: int,
) -> float:
    if k <= 0:
        raise ValueError("k must be a positive integer")
    if not expected_ids:
        raise ValueError("expected_ids must not be empty")
    expected_set = set(expected_ids)
    for rank, doc_id in enumerate(retrieved_ids[:k], start=1):
        if doc_id in expected_set:
            return 1 / rank
    return 0.0

def mean_reciprocal_rank(scores: list[float]) -> float:
    if scores is None or not scores:
        raise ValueError("scores must not be empty")
    for score in scores:
        if (
    isinstance(score, bool)
    or not isinstance(score, (int, float))
    or not math.isfinite(score)
    or not 0.0 <= score <= 1.0
        ):
            raise ValueError("scores must be between 0.0 and 1.0")
    return sum(scores) / len(scores)