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

        # Find currently loaded download links
        links = page.locator("a").evaluate_all(
            """
            elements => elements
                .map(e => e.href)
                .filter(href =>
                    href &&
                    href.includes('/download/')
                )
            """
        )

        new_links = [
            link for link in links
            if link not in seen
        ]

        print(f"Found {len(new_links)} new files")

        for url in new_links:

            seen.add(url)

            try:
                download_page = browser.new_page()

                with download_page.expect_download() as d:
                    download_page.goto(url)

                download = d.value

                filename = download.suggested_filename

                save_path = os.path.join(
                    DOWNLOAD_DIR,
                    filename
                )

                # Skip existing files
                if os.path.isfile(save_path):
                    print(f"Already exists: {filename}")

                    download.cancel()

                    download_page.close()

                    continue

                download.save_as(save_path)

                print(f"Saved: {filename}")

                download_page.close()

                time.sleep(1)

            except Exception as e:
                print(f"Failed: {e}")

        print(f"Seen {len(seen)} total files")

        # Detect end of scrolling
        if len(seen) == last_seen_count:
            same_count += 1
        else:
            same_count = 0

        if same_count >= 3:
            print("No more files found.")
            break

        last_seen_count = len(seen)

        # Scroll further down
        page.evaluate("""
            window.scrollTo(
                0,
                document.body.scrollHeight
            )
        """)

        page.wait_for_timeout(1500)

    browser.close()


with sync_playwright() as playwright:

    if SAVE_NEW_PROFILE:
        login(playwright)

    download_group_files(playwright)
