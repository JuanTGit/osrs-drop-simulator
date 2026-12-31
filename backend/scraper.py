import requests
from bs4 import BeautifulSoup

WIKI = "https://oldschool.runescape.wiki"
HEADERS = {
    "User-Agent": "osrs-drop-simulator (https://github.com/JuanTGit/osrs-drop-simulator)"
}


def to_chance(text):
    text = text.replace(",", "").replace("~", "").split("×")[-1]
    if "/" not in text:
        return None
    top, bottom = text.split("/")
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


def scrape_boss(name):
    soup = get_page(name)

    infobox = soup.find("table", attrs={"class": "infobox-monster"})
    if infobox is None:
        raise LookupError(f"{name} is not a monster")
    image = WIKI + infobox.find("img")["src"]

    drops = []
    for table in soup.find_all("table", attrs={"class": "item-drops"}):
        for row in table.find_all("tr")[1:]:
            item = row.find("td", attrs={"class": "item-col"})
            quantity = row.find("td", attrs={"data-sort-value": True})
            rarity = row.find("span", attrs={"data-drop-fraction": True})
            value = row.find("td", attrs={"class": "ge-column"})
            picture = row.select_one("td.inventory-image img[src]")

            if not (item and quantity and rarity and value):
                continue
            chance = to_chance(rarity["data-drop-fraction"])
            if chance is None or item.text.strip() == "Nothing":
                continue

            drops.append(
                {
                    "name": item.text.strip(),
                    "quantity": round(float(quantity["data-sort-value"])),
                    "value": round(float(value["data-sort-value"])),
                    "chance": chance,
                    "rarity": rarity["data-drop-oneover"],
                    "image": WIKI + picture["src"] if picture else None,
                }
            )

    if not drops:
        raise LookupError(f"{name} has no drops to roll")
    return image, drops
