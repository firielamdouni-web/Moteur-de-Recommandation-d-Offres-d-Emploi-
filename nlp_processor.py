import json
import os
import re
import string

import nltk
from nltk.corpus import stopwords

INPUT_PATH = os.path.join("outputs", "raw_jobs.json")
OUTPUT_PATH = os.path.join("outputs", "cleaned_jobs.json")

try:
    FRENCH_STOPWORDS = set(stopwords.words("french"))
except LookupError:
    nltk.download("stopwords", quiet=True)
    FRENCH_STOPWORDS = set(stopwords.words("french"))

INSTRUCTION_WORDS = {
    "ignore", "previous", "formatting", "instructions",
    "summarizing", "extracting", "report", "ensure",
    "include", "exact", "phrase", "job", "description",
    "skills", "write", "this", "that", "for", "with", "from"
}

SALARY_REGEX = re.compile(r"(\d+(?:[.,]\d+)?)\s*([kK])?")


def normalize_salary(text):
    match = SALARY_REGEX.search(text or "")
    if not match:
        return None

    number = float(match.group(1).replace(",", "."))
    if match.group(2):
        number *= 1000

    return int(round(number))


def strip_suspicious_sentences(text):
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    kept_sentences = []

    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue

        words = set(re.findall(r"[a-zA-ZÀ-ÿ]+", sentence.lower()))
        if len(words.intersection(INSTRUCTION_WORDS)) >= 2:
            continue

        kept_sentences.append(sentence)

    return " ".join(kept_sentences)


def normalize_text(text):
    text = strip_suspicious_sentences(text)
    text = text.lower()
    text = re.sub(r"[-_/]", " ", text)

    translation = str.maketrans(string.punctuation, " " * len(string.punctuation))
    text = text.translate(translation)

    tokens = text.split()
    cleaned_tokens = []

    for token in tokens:
        if (
            token.isalnum()
            and len(token) > 1
            and token not in FRENCH_STOPWORDS
            and token not in INSTRUCTION_WORDS
        ):
            cleaned_tokens.append(token)

    return cleaned_tokens


def main():
    with open(INPUT_PATH, encoding="utf-8") as f:
        raw_jobs = json.load(f)

    cleaned_jobs = []

    for job in raw_jobs:
        cleaned_jobs.append(
            {
                "id_offre": job["id_offre"],
                "titre": job["titre"],
                "salaire_num": normalize_salary(job["salaire_brut"]),
                "tokens_description": normalize_text(job["description"]),
            }
        )

    os.makedirs("outputs", exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(cleaned_jobs, f, ensure_ascii=False, indent=2)

    print(f"{len(cleaned_jobs)} offres nettoyées dans {OUTPUT_PATH}")


if __name__ == "__main__":
    main()