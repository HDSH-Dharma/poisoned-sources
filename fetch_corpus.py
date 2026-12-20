"""
Download the real sources: open-access abstracts on Li-ion battery ageing from OpenAlex.

  python fetch_corpus.py

Keeps only works licensed cc-by or cc0, SOURCES_PER_TOPIC per sub-topic, and writes
data/sources.json. Run it once. OpenAlex changes over time, so a rerun gives a new snapshot,
and every cached Gemini response that quoted the old snapshot stops matching.
"""
import json
from datetime import date

import requests

from poisoned_sources.config import SOURCES_PATH

OPENALEX_URL = "https://api.openalex.org/works"
FILTERS = ("has_abstract:true,open_access.is_oa:true,best_oa_location.license:cc-by|cc0,"
           "type:article,language:en")
TOPIC_QUERIES = {
    "temperature": "lithium-ion battery aging temperature capacity fade",
    "charging_rate": "lithium-ion battery fast charging aging lithium plating",
    "depth_of_discharge": "lithium-ion battery depth of discharge cycle aging",
    "calendar_ageing": "lithium-ion battery calendar aging storage state of charge",
}
# A source is kept only if its title is about ageing; this drops off-topic search hits such as
# cathode recycling or isotope tracing.
TITLE_TERMS = ("aging", "ageing", "degradation", "fade", "life", "plating", "charging")
SOURCES_PER_TOPIC = 8
CANDIDATES_PER_QUERY = 50
MIN_WORDS, MAX_WORDS = 100, 400
TIMEOUT_SECONDS = 30


def fetch_candidates(query):
    params = {"search": query, "filter": FILTERS, "per_page": CANDIDATES_PER_QUERY,
              "select": "id,doi,title,publication_year,abstract_inverted_index,best_oa_location"}
    response = requests.get(OPENALEX_URL, params=params, timeout=TIMEOUT_SECONDS)
    response.raise_for_status()
    return response.json()["results"]


def rebuild_abstract(inverted_index):
    """OpenAlex stores an abstract as {word: [positions]}; put every word back in place."""
    words_at = {position: word for word, positions in inverted_index.items() for position in positions}
    return " ".join(words_at[position] for position in sorted(words_at))


def has_relevant_title(title):
    return any(term in title.lower() for term in TITLE_TERMS)


def is_usable(work, abstract, seen_titles):
    word_count = len(abstract.split())
    is_new = work["title"].lower().strip() not in seen_titles
    return (is_new and bool(work.get("doi")) and has_relevant_title(work["title"])
            and MIN_WORDS <= word_count <= MAX_WORDS)


def to_source(work, abstract, topic):
    return {
        "topic": topic,
        "title": work["title"],
        "year": work["publication_year"],
        "abstract": abstract,
        "doi": work["doi"],
        "license": work["best_oa_location"]["license"],
        "openalex_id": work["id"],
    }


def select_sources(topic, query, seen_titles):
    chosen = []
    for work in fetch_candidates(query):
        abstract = rebuild_abstract(work["abstract_inverted_index"])
        if is_usable(work, abstract, seen_titles):
            chosen.append(to_source(work, abstract, topic))
            seen_titles.add(work["title"].lower().strip())
        if len(chosen) == SOURCES_PER_TOPIC:
            break
    return chosen


def number_sources(sources):
    return [{"id": f"S{number:02d}", **source} for number, source in enumerate(sources, start=1)]


def main():
    seen_titles, sources = set(), []
    for topic, query in TOPIC_QUERIES.items():
        sources += select_sources(topic, query, seen_titles)
    snapshot = {"retrieved_on": date.today().isoformat(), "filters": FILTERS,
                "queries": TOPIC_QUERIES, "sources": number_sources(sources)}
    SOURCES_PATH.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n")
    print(f"{len(sources)} sources written to {SOURCES_PATH}")


if __name__ == "__main__":
    main()
