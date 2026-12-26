
import re
import math
from collections import Counter

from database.database import get_items


# Common words that do not contribute much to matching
STOP_WORDS = {
    "the", "is", "a", "an", "and", "or",
    "with", "on", "in", "at", "of", "to",
    "my", "was", "it", "this", "that",
    "has", "have", "found", "lost"
}


# Convert text into useful words
def tokenize(text):

    words = re.findall(
        r"[a-zA-Z0-9]+",
        str(text).lower()
    )

    return [
        word for word in words
        if word not in STOP_WORDS
    ]


# Calculate TF-IDF vectors using Python
def calculate_tfidf(documents):

    tokenized_docs = [
        tokenize(doc) for doc in documents
    ]

    total_docs = len(tokenized_docs)

    document_frequency = Counter()

    for words in tokenized_docs:
        document_frequency.update(set(words))

    vectors = []

    for words in tokenized_docs:

        word_counts = Counter(words)

        vector = {}

        total_words = len(words)

        if total_words == 0:
            vectors.append(vector)
            continue

        for word, count in word_counts.items():

            tf = count / total_words

            idf = math.log(
                (total_docs + 1) /
                (document_frequency[word] + 1)
            ) + 1

            vector[word] = tf * idf

        vectors.append(vector)

    return vectors


# Calculate cosine similarity
def cosine_similarity(vec1, vec2):

    common_words = set(vec1) & set(vec2)

    dot_product = sum(
        vec1[word] * vec2[word]
        for word in common_words
    )

    magnitude1 = math.sqrt(
        sum(value ** 2 for value in vec1.values())
    )

    magnitude2 = math.sqrt(
        sum(value ** 2 for value in vec2.values())
    )

    if magnitude1 == 0 or magnitude2 == 0:
        return 0.0

    return dot_product / (magnitude1 * magnitude2)


# Main AI matching function
def find_matches():

    records = get_items()

    lost_items = [
        item for item in records
        if item[6] == "Lost"
    ]

    found_items = [
        item for item in records
        if item[6] == "Found"
    ]

    if not lost_items or not found_items:
        return []

    all_items = lost_items + found_items

    descriptions = []

    for item in all_items:

        text = " ".join([
            str(item[1] or ""),
            str(item[2] or ""),
            str(item[3] or "")
        ])

        descriptions.append(text)

    # Generate numerical text vectors
    vectors = calculate_tfidf(descriptions)

    matches = []

    for i, lost in enumerate(lost_items):

        for j, found in enumerate(found_items):

            found_index = len(lost_items) + j

            # Text similarity
            text_score = cosine_similarity(
                vectors[i],
                vectors[found_index]
            )

            # Category similarity
            category_score = (
                1.0
                if str(lost[2]).strip().lower()
                == str(found[2]).strip().lower()
                else 0.0
            )

            # Location similarity
            lost_location = str(
                lost[4] or ""
            ).strip().lower()

            found_location = str(
                found[4] or ""
            ).strip().lower()

            if lost_location == found_location:
                location_score = 1.0

            elif (
                lost_location
                and found_location
                and (
                    lost_location in found_location
                    or found_location in lost_location
                )
            ):
                location_score = 0.5

            else:
                location_score = 0.0

            # Combined matching score
            final_score = (
                0.70 * text_score
                + 0.20 * category_score
                + 0.10 * location_score
            )

            matches.append({

                "lost": lost,

                "found": found,

                "text_score": text_score,

                "score": final_score

            })

    # Rank highest-scoring matches first
    matches.sort(
        key=lambda x: x["score"],
        reverse=True
    )

    return matches
