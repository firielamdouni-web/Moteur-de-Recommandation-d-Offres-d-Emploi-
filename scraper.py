import json
import os
import time

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://www-inf.telecom-sudparis.eu/COURS/CSC4538/Supports/"


def clean_text(text):
    return " ".join(text.split())


def fetch_page(student_id, page_number):
    params = {
        "page": "exercices/project",
        "id": student_id,
        "p": page_number,
    }
    response = requests.get(BASE_URL, params=params, timeout=20)
    response.raise_for_status()
    response.encoding = "utf-8"
    return response.text


def has_next_page(html):
    soup = BeautifulSoup(html, "html.parser")
    for link in soup.find_all("a"):
        if link.get_text(strip=True).lower() == "suivant":
            return True
    return False


def get_clean_text(tag):
    if tag is None:
        return ""

    soup = BeautifulSoup(str(tag), "html.parser")

    # Supprime les scripts et styles (polluent le texte)
    for node in soup.find_all(["script", "style", "noscript"]):
        node.decompose()

    # Supprime les éléments stylés comme invisibles (display:none, opacity, etc.)
    for node in soup.find_all(True):
        style = node.get("style", "").lower()
        classes = " ".join(node.get("class", [])).lower()

        if (
            "display:none" in style
            or "visibility:hidden" in style
            or "opacity" in style  # ← Match opacity:0, opacity:0.01, etc.
            or "font-size:0" in style
            or "font-size:1px" in style
            or "width:1px" in style
            or "height:1px" in style
            or "overflow:hidden" in style
            or "sr-only" in classes
        ):
            node.decompose()

    return clean_text(soup.get_text(" ", strip=True))


def parse_offers(html):
    soup = BeautifulSoup(html, "html.parser")
    offers = []

    for card in soup.find_all("div", attrs={"data-ref": True}):
        offer_id = card.get("data-ref", "").strip()

        title_tag = card.find("h2")
        title = get_clean_text(title_tag)

        description = ""
        salary = ""

        for block in card.find_all(["div", "p"]):
            text = get_clean_text(block)
            if not text:
                continue

            if "rémunération" in text.lower():
                salary = text
                continue

            if len(text) > len(description):
                description = text

        if offer_id:
            offers.append(
                {
                    "id_offre": offer_id,
                    "titre": title,
                    "description": description,
                    "salaire_brut": salary,
                }
            )

    return offers


def scrape_all(student_id):
    all_offers = []
    page = 1

    while True:
        print(f"Page {page}...")
        html = fetch_page(student_id, page)
        offers = parse_offers(html)

        if not offers:
            break

        all_offers.extend(offers)

        if not has_next_page(html):
            break

        page += 1
        time.sleep(0.3)

    return all_offers


def main():
    student_id = "famdouni"
    output_path = os.path.join("outputs", "raw_jobs.json")
    os.makedirs("outputs", exist_ok=True)

    offers = scrape_all(student_id)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(offers, f, ensure_ascii=False, indent=2)

    print(f"Total: {len(offers)} offres extraites")
    print(f"Fichier écrit: {output_path}")


if __name__ == "__main__":
    main()