import snowballstemmer

STOPWORDS = {"a", "an", "and", "are", "as", "at", "be", "but", "by",
"for", "if", "in", "into", "is", "it", "no", "not", "of",
"on", "or", "such", "that", "the", "their", "then", "there",
"these", "they", "this", "to", "was", "will", "with",}
stemmer = snowballstemmer.stemmer("english")


def clean_tokens(tokens, stopwords=False, stemming=False):
    if stopwords:
        tokens = [token for token in tokens if token not in STOPWORDS]
    if stemming:
        tokens = [stemmer.stemWord(token) if "-" not in token else token for token in tokens ]
    return tokens