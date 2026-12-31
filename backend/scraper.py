import requests
from bs4 import BeautifulSoup

WIKI = "https://oldschool.runescape.wiki"
HEADERS = {
    "User-Agent": "osrs-drop-simulator (https://github.com/JuanTGit/osrs-drop-simulator)"
}
RARE = 1 / 100
WORDS = {"Common": 4, "Uncommon": 1, "Rare": 0.1, "Very rare": 0.01}


def to_chance(text):
    top, bottom = text.replace(",", "").replace("~", "").split("×")[-1].split("/")
    return float(top) / float(bottom)


def get_page(name):
    response = requests.get(
        f"{WIKI}/api.php",
        params={
            "action": "parse",
            "page": name,
            "redirects": 1,
            "prop": "text",
            "format": "json",
            "formatversion": 2,
        },
        headers=HEADERS,
        timeout=10,
    )
    response.raise_for_status()
    data = response.json()
    if "error" in data:
        raise LookupError(f"No wiki page called {name}")
    return BeautifulSoup(data["parse"]["text"], "html.parser")


def balance(drops):
    # Each kill gives one drop, so all the chances have to add up to 1.
    # Rare drops keep their exact rate, and the others are adjusted to fit around them.
    rare = [d for d in drops if d["chance"] and d["chance"] < RARE]
    common = [d for d in drops if d["chance"] and d["chance"] >= RARE]
    wordy = [d for d in drops if not d["chance"]]

    left = 1 - sum(d["chance"] for d in rare)
    common_total = sum(d["chance"] for d in common)
    spare = left - common_total

    if wordy and spare > 0:
        parts = sum(WORDS[d["rarity"]] for d in wordy)
        for d in wordy:
            d["chance"] = spare * WORDS[d["rarity"]] / parts
    else:
        for d in common:
            d["chance"] *= left / common_total
    return [d for d in drops if d["chance"]]


def scrape_boss(name):
    soup = get_page(name)

    infobox = soup.find("table", attrs={"class": "infobox-monster"})
    if infobox is None:
        raise LookupError(f"{name} is not a monster")
    image = WIKI + infobox.find("img")["src"]

    drops, seen = [], set()
    for table in soup.find_all("table", attrs={"class": "item-drops"}):
        for row in table.find_all("tr")[1:]:
            item = row.find("td", attrs={"class": "item-col"})
            amount = row.find("td", attrs={"data-sort-value": True})
            price = row.find("td", attrs={"class": "ge-column"})
            picture = row.select_one("td.inventory-image img[src]")
            if not (item and amount and price):
                continue

            fraction = row.find("span", attrs={"data-drop-fraction": True})
            word = row.find_all("td")[3].text.split("[")[0].strip()
            if not fraction and word not in WORDS:
                continue

            item_name = item.text.strip()
            most = float(amount["data-sort-value"])
            if item_name == "Nothing" or (item_name, most) in seen:
                continue
            seen.add((item_name, most))

            least = (
                float(amount.text.split("–")[0].replace(",", ""))
                if "–" in amount.text
                else most
            )
            quantity = max(1, round((least + most) / 2))

            drops.append(
                {
                    "name": item_name,
                    "quantity": quantity,
                    "value": round(float(price["data-sort-value"]) * quantity / most),
                    "chance": (
                        to_chance(fraction["data-drop-fraction"]) if fraction else None
                    ),
                    "rarity": fraction["data-drop-oneover"] if fraction else word,
                    "image": WIKI + picture["src"] if picture else None,
                }
            )

    if not drops:
        raise LookupError(f"{name} has no drops to roll")
    return image, balance(drops)
