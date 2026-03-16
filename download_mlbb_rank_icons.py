from selenium import webdriver
from selenium.webdriver.common.by import By
import requests
import os
import re
import time

url = "https://www.mobilelegends.com/rank"

# Folder for hero icons
os.makedirs("mlbb_heroes", exist_ok=True)

# Open browser
driver = webdriver.Chrome()
driver.get(url)

# Give time for your manual scrolling
print("Please scroll to the bottom of the page in the browser. Waiting 15 seconds...")
time.sleep(15)  # adjust this if you need more time

# Now grab all hero cards currently in the DOM
heroes = driver.find_elements(By.CSS_SELECTOR, ".mt-empty")
hero_urls = {}

for hero in heroes:
    try:
        name = hero.find_element(By.TAG_NAME, "span").text.strip()
        if not re.match(r"^[A-Za-z\s\-']+$", name):
            continue
        img = hero.find_element(By.TAG_NAME, "img")
        src = img.get_attribute("src")
        filename = name.lower().replace(" ", "_") + ".png"
        if filename not in hero_urls:
            hero_urls[filename] = src
    except:
        pass

driver.quit()

print("Total unique heroes found:", len(hero_urls))

# Download images
count = 0
for filename, src in hero_urls.items():
    try:
        data = requests.get(src).content
        with open(f"mlbb_heroes/{filename}", "wb") as f:
            f.write(data)
        print("Downloaded:", filename)
        count += 1
    except:
        pass

print("Downloaded total:", count)