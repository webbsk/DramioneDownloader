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
    browser = get_browser(playwright)

    page = browser.new_page()

    print("Opening group files page...")

    page.goto(GROUP_FILES_URL, wait_until="domcontentloaded")

    time.sleep(5)

    seen = set()
    same_count = 0
    last_seen_count = 0

    while True:

        # Find clickable file elements (Facebook changes this often)
        file_links = page.locator("a").all()

        new_pages = []

        for link in file_links:
            try:
                href = link.get_attribute("href")
                text = link.inner_text().strip()

                if not href:
                    continue

                # heuristic: files usually contain 'file' or are in group context
                if "file" not in href and "groups" not in href:
                    continue

                if href in seen:
                    continue

                seen.add(href)
                new_pages.append(href)

            except:
                continue

        print(f"Found {len(new_pages)} new file pages")

        for href in new_pages:

            try:
                file_page = browser.new_page()

                file_page.goto("https://www.facebook.com" + href)

                file_page.wait_for_timeout(2000)

                # look for download button
                download_btn = file_page.locator(
                    'text="Download"'
                )

                if download_btn.count() == 0:
                    print("No download button found, skipping")
                    file_page.close()
                    continue

                with file_page.expect_download() as d:
                    download_btn.first.click()

                download = d.value

                filename = download.suggested_filename
                save_path = os.path.join(DOWNLOAD_DIR, filename)

                if os.path.exists(save_path):
                    print(f"Skipping existing: {filename}")
                    download.cancel()
                else:
                    download.save_as(save_path)
                    print(f"Saved: {filename}")

                file_page.close()

            except Exception as e:
                print("Failed:", e)

        print(f"Total seen: {len(seen)}")

        if len(seen) == last_seen_count:
            same_count += 1
        else:
            same_count = 0

        if same_count >= 3:
            print("No more files detected.")
            break

        last_seen_count = len(seen)

        # scroll to load more
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(2000)

    browser.close()


with sync_playwright() as playwright:

    if SAVE_NEW_PROFILE:
        login(playwright)

    download_group_files(playwright)
