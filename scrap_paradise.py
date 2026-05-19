"""
Scraper universparadiscount.ma/4-visage
- Collecte les liens AU FUR ET À MESURE du scroll (évite la saturation DOM)
- Redémarre Chrome tous les 100 fiches produit
- Sauvegarde progressive + reprise automatique après crash
- Colonnes : nom, categorie, nom_complet, description, tags
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException, TimeoutException, WebDriverException
import csv, json, time, re, os

BASE_URL      = "https://universparadiscount.ma/4-visage"
CSV_FILE      = "produits_visage.csv"
LINKS_FILE    = "all_links.json"     # liens + nom + catégorie collectés pendant le scroll
PROGRESS_FILE = "progress.json"      # liens des fiches déjà scrapées
COLS          = ["nom", "categorie", "nom_complet", "description", "tags"]
RESTART_EVERY = 80    # redémarre Chrome tous les N produits
SAVE_EVERY    = 30    # sauvegarde CSV tous les N produits
SCROLL_PAUSE  = 2.0   # secondes entre chaque scroll


def get_driver():
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1280,900")
    options.add_argument("--blink-settings=imagesEnabled=false")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
    d = webdriver.Chrome(options=options)
    d.set_page_load_timeout(30)
    return d


# ── Collecte pendant le scroll ────────────────────────────────────────────────
def scroll_and_collect(driver):
    """
    Scroll page par page et extrait les données de chaque carte AU FUR ET À MESURE.
    Retourne une liste de dicts {nom, categorie, lien}.
    """
    seen_links = set()
    all_products = []
    stable = 0
    last_count = 0

    print("[*] Scroll + collecte en cours...")

    while True:
        # Extraire les cards actuellement visibles
        cards = driver.find_elements(By.CSS_SELECTOR, "div.js-product")
        for card in cards:
            try:
                lien = card.find_element(By.CSS_SELECTOR, "a").get_attribute("href")
            except NoSuchElementException:
                lien = "N/A"

            if lien in seen_links:
                continue
            seen_links.add(lien)

            p = {"nom": "N/A", "categorie": "", "lien": lien}
            try:
                p["nom"] = card.find_element(By.CSS_SELECTOR, "div.product_name").text.strip()
            except NoSuchElementException:
                pass
            try:
                p["categorie"] = card.find_element(By.CSS_SELECTOR, "div.ax-product-cats").text.strip()
            except NoSuchElementException:
                pass
            all_products.append(p)

        current = len(all_products)
        print(f"    {current} produits collectés...")

        # Scroll vers le bas
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(SCROLL_PAUSE)

        if current == last_count:
            stable += 1
            if stable >= 3:
                break
        else:
            stable = 0
        last_count = current

    print(f"[+] Collecte terminée : {len(all_products)} produits")
    return all_products


# ── Scraping fiche produit ────────────────────────────────────────────────────
def scrape_detail(driver, url):
    detail = {"nom_complet": "N/A", "description": "N/A", "tags": ""}
    try:
        driver.get(url)
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "h1"))
        )
    except (TimeoutException, WebDriverException):
        return detail

    for sel in ["h1.product_title", "h1.h1", "h1"]:
        try:
            detail["nom_complet"] = driver.find_element(By.CSS_SELECTOR, sel).text.strip()
            break
        except NoSuchElementException:
            continue

    try:
        desc = driver.find_element(
            By.XPATH, "//div[starts-with(@id,'product-description-short-')]"
        )
        detail["description"] = re.sub(r'\s+', ' ', desc.text.strip())
    except (NoSuchElementException, WebDriverException):
        pass

    try:
        tag_links = driver.find_elements(
            By.XPATH,
            "//span[contains(@class,'label') and contains(text(),'Tags')]"
            "/following-sibling::a[contains(@href,'tag=')] | "
            "//span[contains(@class,'label') and contains(text(),'Tags')]"
            "/../a[contains(@href,'tag=')]"
        )
        if not tag_links:
            tag_links = driver.find_elements(
                By.XPATH, "//a[contains(@href,'/Chercher?tag=')]"
            )
        detail["tags"] = ", ".join(t.text.strip() for t in tag_links if t.text.strip())
    except Exception:
        pass

    return detail


# ── Persistance ───────────────────────────────────────────────────────────────
def load_progress():
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    return set()

def save_progress(done):
    with open(PROGRESS_FILE, "w", encoding="utf-8") as f:
        json.dump(list(done), f)

def append_csv(rows):
    exists = os.path.exists(CSV_FILE)
    with open(CSV_FILE, "a", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=COLS, extrasaction="ignore")
        if not exists:
            w.writeheader()
        w.writerows(rows)


# ── Main ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":

    # Étape 1 : récupérer tous les liens (avec reprise si all_links.json existe déjà)
    if os.path.exists(LINKS_FILE):
        with open(LINKS_FILE, "r", encoding="utf-8") as f:
            all_products = json.load(f)
        print(f"[*] Liens déjà collectés : {len(all_products)} produits (depuis {LINKS_FILE})")
    else:
        print(f"[*] Ouverture de {BASE_URL} ...")
        driver = get_driver()
        try:
            driver.get(BASE_URL)
            WebDriverWait(driver, 20).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "div.js-product"))
            )
            time.sleep(2)
            all_products = scroll_and_collect(driver)
        finally:
            driver.quit()

        with open(LINKS_FILE, "w", encoding="utf-8") as f:
            json.dump(all_products, f, ensure_ascii=False)
        print(f"[+] Liens sauvegardés dans {LINKS_FILE}")

    total = len(all_products)

    # Étape 2 : scraper les fiches (avec reprise)
    done_links = load_progress()
    pending    = [p for p in all_products if p["lien"] not in done_links]
    print(f"[*] Déjà traités : {len(done_links)} | Restants : {len(pending)}\n")

    driver = get_driver()
    batch  = []

    try:
        for i, product in enumerate(pending, 1):
            lien = product["lien"]
            idx  = len(done_links) + i
            print(f"  [{idx}/{total}] {product.get('nom','')[:70]}")

            # Redémarre Chrome périodiquement
            if i > 1 and (i - 1) % RESTART_EVERY == 0:
                print("  [~] Redémarrage Chrome...")
                driver.quit()
                time.sleep(3)
                driver = get_driver()

            if lien != "N/A":
                try:
                    detail = scrape_detail(driver, lien)
                    product.update(detail)
                except WebDriverException as e:
                    print(f"    [!] WebDriver error, redémarrage... ({str(e)[:60]})")
                    try:
                        driver.quit()
                    except Exception:
                        pass
                    time.sleep(5)
                    driver = get_driver()

            batch.append(product)
            done_links.add(lien)

            if len(batch) >= SAVE_EVERY:
                append_csv(batch)
                save_progress(done_links)
                print(f"  [+] Sauvegarde : {len(done_links)}/{total}")
                batch = []

            time.sleep(0.8)

    except KeyboardInterrupt:
        print("\n[!] Arrêt manuel")

    finally:
        if batch:
            append_csv(batch)
            save_progress(done_links)
        try:
            driver.quit()
        except Exception:
            pass

    print(f"\n[✓] {len(done_links)}/{total} produits dans {CSV_FILE}")
    if len(done_links) >= total:
        for f in [PROGRESS_FILE, LINKS_FILE]:
            if os.path.exists(f):
                os.remove(f)
        print("[✓] Fichiers temporaires supprimés — scraping complet !")