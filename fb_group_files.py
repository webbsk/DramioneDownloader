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

    # Scroll to load more files
    for _ in range(10):
        page.mouse.wheel(0, 5000)
        time.sleep(2)

    # Extract download links
    links = page.locator("a").evaluate_all(
        """
        elements => [...new Set(
            elements
                .map(e => e.href)
                .filter(href =>
                    href &&
                    href.includes('/download/')
                )
        )]
        """
    )

    print(f"Found {len(links)} files")

    for i, url in enumerate(links, start=1):
        try:
            print(f"[{i}/{len(links)}] Downloading...")

            with page.expect_download() as download_info:
                page.goto(url)

            download = download_info.value

            filename = download.suggested_filename

            save_path = os.path.join(
                DOWNLOAD_DIR,
                filename
            )

            # Skip if already downloaded
            if os.path.exists(save_path):
                print(f"Skipping existing file: {filename}")

                # Remove temp download
                download.cancel()

                continue

            download.save_as(save_path)

            print(f"Saved: {filename}")

            time.sleep(2)

        except Exception as e:
            print(f"Failed: {e}")

    browser.close()


with sync_playwright() as playwright:

    if SAVE_NEW_PROFILE:
        login(playwright)

    download_group_files(playwright)
