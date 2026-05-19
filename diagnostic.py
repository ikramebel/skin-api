"""
Diagnostic pagination/scroll - trouve comment tous les produits sont chargés
"""
 
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
 
URL = "https://universparadiscount.ma/4-visage"
 
options = Options()
options.add_argument("--window-size=1280,900")
options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36")
driver = webdriver.Chrome(options=options)
 
driver.get(URL)
time.sleep(4)
 
print("=== NOMBRE DE PRODUITS VISIBLES ===")
cards = driver.find_elements(By.CSS_SELECTOR, "div.js-product")
print(f"  Au chargement initial : {len(cards)} produits")
 
print("\n=== RECHERCHE BOUTON 'VOIR PLUS' / 'LOAD MORE' ===")
for sel in [
    "a[data-action='load-more']", "button[data-action='load-more']",
    ".load-more", "#load-more", "a.load_more", "button.load_more",
    "a[class*='more']", "button[class*='more']",
    "a[class*='load']", "button[class*='load']",
    ".btn-load-more", "#btnLoadMore",
]:
    els = driver.find_elements(By.CSS_SELECTOR, sel)
    if els:
        print(f"  ✅ Bouton trouvé : '{sel}' → texte='{els[0].text}'")
 
print("\n=== RECHERCHE PAGINATION ===")
for sel in [
    "ul.page-list", "nav.pagination", ".pagination",
    "a[rel='next']", "a[data-page]", ".page-list",
    "a[class*='next']", "button[class*='next']",
]:
    els = driver.find_elements(By.CSS_SELECTOR, sel)
    if els:
        print(f"  ✅ '{sel}' → {len(els)} élément(s), texte='{els[0].text[:60]}'")
 
print("\n=== SCROLL TEST ===")
before = len(driver.find_elements(By.CSS_SELECTOR, "div.js-product"))
driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
time.sleep(3)
after = len(driver.find_elements(By.CSS_SELECTOR, "div.js-product"))
print(f"  Avant scroll : {before} | Après scroll : {after}")
if after > before:
    print("  ✅ SCROLL INFINI détecté !")
else:
    print("  ❌ Pas de scroll infini")
 
print("\n=== TOTAL AFFICHÉ SUR LA PAGE ===")
for sel in [".total-products", ".showing", "p.showing", "div[class*='total']", "span[class*='total']"]:
    els = driver.find_elements(By.CSS_SELECTOR, sel)
    if els:
        print(f"  ✅ '{sel}' → '{els[0].text}'")
 
print("\n[*] Fermeture dans 8 secondes...")
time.sleep(8)
driver.quit()