import pytest
from advanced_agentic_rag.evaluation.metrics import recall_at_k , precision_at_k, reciprocal_rank_at_k , mean_reciprocal_rank
def test_recall_at_k_partial_match():
    expected_ids = ["SEC-104-v2.0","SEC-106-v1.0"]
    retrieved_ids = ["SEC-104-v2.0","SEC-107-v1.0","SEC-108-v1.0","SEC-106-v1.0"]
    K = 3
    recall = recall_at_k(expected_ids, retrieved_ids, K)
    assert recall == 0.5

def test_recall_full_match():
    expected_ids = ["SEC-104-v2.0","SEC-106-v1.0"]
    retrieved_ids = ["SEC-107-v1.0","SEC-106-v1.0","SEC-104-v2.0"]
    K = 3
    recall = recall_at_k(expected_ids, retrieved_ids, K)
    assert recall == 1.0
    
def test_recall_duplicate_expected_ids():
    expected_ids = ["SEC-104-v2.0","SEC-104-v2.0","SEC-106-v1.0"]
    retrieved_ids = ["SEC-104-v2.0","SEC-107-v1.0","SEC-106-v1.0"]
    K = 3
    recall = recall_at_k(expected_ids, retrieved_ids, K)
    assert recall == 1.0


def test_recall_invalid_k():
    expected_ids = ["SEC-104-v2.0","SEC-106-v1.0"]
    retrieved_ids = ["SEC-104-v2.0","SEC-107-v1.0","SEC-106-v1.0"]
    K = 0 
    with pytest.raises(ValueError, match="k must be a positive integer"):
        recall = recall_at_k(expected_ids, retrieved_ids, K)
        

def test_recall_empty_expected_ids():
    expected_ids = []
    retrieved_ids = ["SEC-104-v2.0","SEC-107-v1.0","SEC-106-v1.0"]
    K = 3
    with pytest.raises(ValueError, match="expected_ids must not be empty"):
        recall = recall_at_k(expected_ids, retrieved_ids, K)
        
def test_recall_empty_retrieved_ids():
    expected_ids = ["SEC-104-v2.0","SEC-106-v1.0"]
    retrieved_ids = []
    K = 3
    recall = recall_at_k(expected_ids, retrieved_ids, K)
    assert recall == 0.0

def test_precision_at_k_partial_match():
    expected_ids = ["SEC-104-v2.0","SEC-106-v1.0"]
    retrieved_ids = ["SEC-104-v2.0","SEC-107-v1.0","SEC-108-v1.0","SEC-106-v1.0"]
    K = 3
    precision = precision_at_k(expected_ids, retrieved_ids, K)
    assert precision == 1/3

def test_precision_full_match():
    expected_ids = ["SEC-104-v2.0","SEC-106-v1.0"]
    retrieved_ids = ["SEC-107-v1.0","SEC-106-v1.0","SEC-104-v2.0"]
    K = 3
    precision = precision_at_k(expected_ids, retrieved_ids, K)
    assert precision == 2/3

def test_precision_duplicate_expected_ids():
    expected_ids = ["SEC-104-v2.0","SEC-104-v2.0","SEC-106-v1.0"]
    retrieved_ids = ["SEC-104-v2.0","SEC-107-v1.0","SEC-106-v1.0"]
    K = 3
    precision = precision_at_k(expected_ids, retrieved_ids, K)
    assert precision == 2/3

def test_precision_empty_expected_ids():
    expected_ids = []
    retrieved_ids = ["SEC-104-v2.0","SEC-107-v1.0","SEC-106-v1.0"]
    K = 3
    with pytest.raises(ValueError, match="expected_ids must not be empty"):
        precision = precision_at_k(expected_ids, retrieved_ids, K)

def test_precision_invalid_k():
    expected_ids = ["SEC-104-v2.0","SEC-106-v1.0"]
    retrieved_ids = ["SEC-104-v2.0","SEC-107-v1.0","SEC-106-v1.0"]
    K = 0 
    with pytest.raises(ValueError, match="k must be a positive integer"):
        precision = precision_at_k(expected_ids, retrieved_ids, K)
        
def test_reciprocal_rank_second_position():
    expected_ids = ["SEC-104-v2.0","SEC-106-v1.0"]
    retrieved_ids = ["SEC-107-v1.0","SEC-104-v2.0","SEC-106-v1.0"]
    K = 3
    rr = reciprocal_rank_at_k(expected_ids, retrieved_ids, K)
    assert rr == 1/2

def test_mean_reciprocal_rank():
    scores = [1/1, 1/2, 0]
    mrr = mean_reciprocal_rank(scores)
    assert mrr == pytest.approx((1 + 1/2 + 0) / 3)

def test_mean_reciprocal_rank_invalid_scores():
    scores = [1/1, 1/2, -0.1]
    with pytest.raises(ValueError, match="scores must be between 0.0 and 1.0"):
        mrr = mean_reciprocal_rank(scores)

def test_mean_reciprocal_rank_empty_scores():
    scores = []
    with pytest.raises(ValueError, match="scores must not be empty"):
        mrr = mean_reciprocal_rank(scores)

def test_reciprocal_rank_outside_top_k():
    expected_ids = ["SEC-106-v1.0"]
    retrieved_ids = ["SEC-107-v1.0","SEC-104-v2.0","SEC-108-v1.0","SEC-109-v1.0","SEC-105-v1.0","SEC-106-v1.0"]
    K = 5
    rr = reciprocal_rank_at_k(expected_ids, retrieved_ids, K)
    assert rr == 0.0