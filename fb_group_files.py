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

    downloads = []

    def log_response(response):
        try:
            url = response.url

            if (
                "graphql" in url or
                "attachment" in url or
                "files" in url
            ):
                print("[DEBUG] captured response:", url)

                body = response.text()

                downloads.append(body)

                if (
                    "download" in body.lower() or
                    "attachment" in body.lower() or
                    "filename" in body.lower() or
                    ".pdf" in body.lower() or
                    ".epub" in body.lower() or
                    ".mobi" in body.lower()
                ):
                    print("\n[DEBUG] POSSIBLE FILE RESPONSE\n")
                    print(body[:2000])
                    print("\n--- END ---\n")

        except Exception as e:
            print("[DEBUG] response hook error:", e)

    page.on("response", log_response)

    page.set_default_timeout(60000)

    print("Opening group files page...")

    page.goto(GROUP_FILES_URL)

    page.wait_for_timeout(5000)

    while True:

        page.evaluate(
            "window.scrollTo(0, document.body.scrollHeight)"
        )

        page.wait_for_timeout(3000)

        print("[DEBUG] responses captured:", len(downloads))

with sync_playwright() as playwright:

    if SAVE_NEW_PROFILE:
        login(playwright)

    download_group_files(playwright)
