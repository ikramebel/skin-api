"""
Collecte tous les liens via scroll infini
Redémarre Chrome tous les 500 produits pour éviter le crash mémoire
Sauvegarde progressive dans all_links.json
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException, WebDriverException
import json, time, os

BASE_URL   = "https://universparadiscount.ma/4-visage"
LINKS_FILE = "all_links.json"
RESTART_EVERY = 500   # redémarre Chrome tous les N produits collectés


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


def get_last_link_position(driver, seen_links):
    """
    Retourne la position Y du dernier élément déjà collecté
    pour savoir jusqu'où scroller au redémarrage.
    """
    cards = driver.find_elements(By.CSS_SELECTOR, "div.js-product")
    last_y = 0
    for card in cards:
        try:
            lien = card.find_element(By.CSS_SELECTOR, "a").get_attribute("href")
            if lien in seen_links:
                y = driver.execute_script("return arguments[0].getBoundingClientRect().top + window.scrollY;", card)
                last_y = max(last_y, y)
        except Exception:
            pass
    return last_y


def scroll_collect(driver, seen_links, all_products, start_scroll_y=0):
    """
    Scroll depuis start_scroll_y, collecte les nouveaux produits.
    S'arrête quand plus rien de nouveau OU quand len(all_products) % RESTART_EVERY == 0.
    Retourne (all_products, seen_links, finished)
    """
    # Aller directement à la position de reprise
    if start_scroll_y > 0:
        driver.execute_script(f"window.scrollTo(0, {max(0, start_scroll_y - 200)});")
        time.sleep(1)

    stable = 0
    last_count = len(all_products)
    next_restart = ((last_count // RESTART_EVERY) + 1) * RESTART_EVERY

    while True:
        # Extraire les cards visibles
        cards = driver.find_elements(By.CSS_SELECTOR, "div.js-product")
        for card in cards:
            try:
                lien = card.find_element(By.CSS_SELECTOR, "a").get_attribute("href")
            except NoSuchElementException:
                continue
            if not lien or lien in seen_links:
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

        # Redémarrage Chrome au seuil
        if current >= next_restart:
            print(f"  [~] Seuil {next_restart} atteint — redémarrage Chrome")
            # Sauvegarde avant redémarrage
            with open(LINKS_FILE, "w", encoding="utf-8") as f:
                json.dump(all_products, f, ensure_ascii=False)
            return all_products, seen_links, False  # False = pas fini

        # Scroll vers le bas
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2.0)

        if current == last_count:
            stable += 1
            if stable >= 3:
                return all_products, seen_links, True  # True = fini
        else:
            stable = 0
        last_count = current


if __name__ == "__main__":
    # Charger la progression existante
    if os.path.exists(LINKS_FILE):
        with open(LINKS_FILE, "r", encoding="utf-8") as f:
            all_products = json.load(f)
        seen_links = set(p["lien"] for p in all_products)
        print(f"[*] Reprise : {len(all_products)} liens déjà collectés")
    else:
        all_products = []
        seen_links = set()
        print("[*] Démarrage collecte depuis zéro")

    finished = False

    while not finished:
        print(f"\n[*] Démarrage Chrome ({len(all_products)} produits collectés jusqu'ici)...")
        driver = get_driver()
        try:
            driver.get(BASE_URL)
            WebDriverWait(driver, 20).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "div.js-product"))
            )
            time.sleep(2)

            # Scroller rapidement jusqu'à la position déjà collectée
            if all_products:
                print(f"  [*] Scroll rapide pour rejoindre la position {len(all_products)}...")
                target = len(all_products)
                loaded = 0
                while loaded < target - 50:
                    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                    time.sleep(1.5)
                    loaded = len(driver.find_elements(By.CSS_SELECTOR, "div.js-product"))
                    print(f"    Rechargement : {loaded}/{target}...")
                    if loaded >= target:
                        break
                time.sleep(1)

            all_products, seen_links, finished = scroll_collect(
                driver, seen_links, all_products
            )

        except WebDriverException as e:
            print(f"  [!] Crash Chrome : {str(e)[:80]}")
            finished = False
        finally:
            try:
                driver.quit()
            except Exception:
                pass
            # Sauvegarde après chaque cycle
            with open(LINKS_FILE, "w", encoding="utf-8") as f:
                json.dump(all_products, f, ensure_ascii=False)
            print(f"  [+] Sauvegarde : {len(all_products)} liens dans {LINKS_FILE}")

        if not finished:
            print("  [*] Pause 3s avant redémarrage...")
            time.sleep(3)

    print(f"\n[✓] Collecte terminée : {len(all_products)} produits dans {LINKS_FILE}")