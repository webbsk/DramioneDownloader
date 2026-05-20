from playwright.sync_api import sync_playwright
import os
import time

GROUP_FILES_URL = "https://www.facebook.com/groups/1234061560622696/files/files"

DOWNLOAD_DIR = "downloads"
PROFILE_DIR = "./fb_profile"

# True = re-login and refresh profile
# False = use existing saved login
SAVE_NEW_PROFILE = False

os.makedirs(DOWNLOAD_DIR, exist_ok=True)


def get_browser(playwright):
    return playwright.chromium.launch_persistent_context(
        user_data_dir=PROFILE_DIR,
        headless=False,
        accept_downloads=True
    )


def login(playwright):
    browser = get_browser(playwright)

    page = browser.new_page()

    page.goto("https://www.facebook.com/login")

    print("\nLog into Facebook manually.")
    print("When finished, press ENTER here.\n")

    input()

    browser.close()

    print("Profile saved.")


def download_group_files(playwright):

    browser = playwright.chromium.launch_persistent_context(
        user_data_dir=PROFILE_DIR,
        headless=False,
        accept_downloads=True
    )

    page = browser.new_page()
    page.set_default_timeout(60000)

    print("Opening group files page...")

    page.goto(GROUP_FILES_URL)
    page.wait_for_timeout(5000)

    seen = set()
    same_rounds = 0
    last_seen = 0

    while True:

        # --- file rows / entries (Facebook uses dynamic structure) ---
        file_rows = page.locator('[role="row"]').all()

        new_items = []

        for row in file_rows:
            try:
                # look for a real clickable link inside row
                link = row.locator("a").first

                if link.count() == 0:
                    continue

                href = link.get_attribute("href")

                if not href:
                    continue

                # MUCH looser + correct for Facebook
                if "/groups/" not in href:
                    continue

                if href in seen:
                    continue

                seen.add(href)
                new_items.append(link)

            except:
                continue

        print(f"New items: {len(new_items)}")
        print(f"[DEBUG] raw rows: {len(file_rows)}")
        print(f"[DEBUG] candidate items: {len(new_items)}")


        # --- download by clicking items directly ---
        for row in new_items:

            try:
                # STEP 1: open file preview
                link = row.locator("a").first

                if link.count() == 0:
                    continue

                try:
                    print("[DEBUG] clicking:", link.get_attribute("href"))
                except:
                    print("[DEBUG] clicking: (no href)")
                link.click()
                page.wait_for_timeout(3000)
                print("[DEBUG] URL after click:", page.url)

                # STEP 2: look for download button in preview
                download_btn = page.locator(
                    'text="Download", [aria-label*="Download"], a:has-text("Download")'
                )

                if download_btn.count() == 0:
                    print("No download button in preview, skipping")
                    continue

                with page.expect_download(timeout=15000) as d:
                    download_btn.first.click()

                download = d.value

                filename = download.suggested_filename
                save_path = os.path.join(DOWNLOAD_DIR, filename)

                if os.path.exists(save_path):
                    print("Already exists:", filename)
                    download.cancel()
                else:
                    download.save_as(save_path)
                    print("Saved:", filename)

                # close preview (ESC usually works)
                page.keyboard.press("Escape")
                page.wait_for_timeout(1000)

            except Exception as e:
                print("Skip:", e)

        print(f"Total seen: {len(seen)}")

        # --- stop condition ---
        if len(seen) == last_seen:
            same_rounds += 1
        else:
            same_rounds = 0

        if same_rounds >= 3:
            print("No more files detected.")
            break

        last_seen = len(seen)

        # --- scroll to load more ---
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(2000)

    browser.close()


with sync_playwright() as playwright:

    if SAVE_NEW_PROFILE:
        login(playwright)

    download_group_files(playwright)
