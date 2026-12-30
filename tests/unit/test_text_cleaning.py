import pytest

from advanced_agentic_rag.core.models import Document
from advanced_agentic_rag.retrieval.bm25 import BM25Retriever
from advanced_agentic_rag.retrieval.text_cleaning import clean_tokens

def test_stopwords_on():
    stopwords = True
    stemming = False
    indx_result = BM25Retriever._tokenize("How do i hand it over")
    clean_result = clean_tokens(indx_result, stopwords=stopwords, stemming=stemming)
    assert clean_result == ["how", "do", "i", "hand", "over"]
    
def test_default_changes_nothing():
    stopwords = False
    stemming = False
    indx_result = BM25Retriever._tokenize("How do i hand it over")
    clean_result = clean_tokens(indx_result)
    assert clean_result == ["how", "do", "i", "hand", "it", "over"]
    
def test_stemming_on():
    stopwords = False
    stemming = True
    indx_result = BM25Retriever._tokenize("which policies cover refunds")
    clean_result = clean_tokens(indx_result, stopwords=stopwords, stemming=stemming)
    assert clean_result == ["which", "polici", "cover", "refund"]
    
def test_stemming_keeps_ids():
    stopwords = False
    stemming = True
    indx_result = BM25Retriever._tokenize("SEC-104 SYS-BILL")
    clean_result = clean_tokens(indx_result, stopwords=stopwords, stemming=stemming)
    assert "sec-104" in clean_result
    assert "sys-bill" in clean_result
    #assert clean_result == ["sec-104", "sys-bill"]