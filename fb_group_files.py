from playwright.sync_api import sync_playwright
import os
import time

GROUP_FILES_URL = "https://www.facebook.com/groups/1234061560622696/files/files"

DOWNLOAD_DIR = "downloads"
PROFILE_DIR = "./fb_profile"

# True = re-login and refresh profile
# False = use existing saved login
SAVE_NEW_PROFILE = False
DOWNLOAD_DELAY_MS = 5000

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
    #||
    def log_response(response):
        try:
            url = response.url

            if "graphql" not in url:
                return

            body = response.text()

            if "group_docs_and_files" not in body:
                return

            data = response.json()

            edges = (
                data["data"]["node"]["group_docs_and_files"]["edges"]
            )

            print(f"[DEBUG] files found: {len(edges)}")

            for edge in edges:

                try:
                    node = edge["node"]

                    filename = node["name"]
                    download_url = node["download_url"]

                    save_path = os.path.join(
                        DOWNLOAD_DIR,
                        filename
                    )

                    # skip existing
                    if os.path.exists(save_path):
                        print(f"Skipping existing: {filename}")
                        continue

                    print(f"Downloading: {filename}")

                    # use browser cookies automatically
                    download_page = browser.new_page()

                    with download_page.expect_download() as d:

                        try:
                            download_page.goto(
                                download_url,
                                wait_until="domcontentloaded"
                            )
                        except:
                            pass

                    download = d.value
                    download.save_as(save_path)

                    print(f"Saved: {filename}")

                    page.wait_for_timeout(DOWNLOAD_DELAY_MS)

                except Exception as e:
                    print("[DEBUG] file parse/download error:", e)

        except Exception as e:
            print("[DEBUG] response hook error:", e)

    #||
    page.on("response", log_response)

    page.set_default_timeout(60000)

    print("Opening group files page...")

    page.goto(GROUP_FILES_URL)

    page.wait_for_timeout(5000)

    #||
    for _ in range(30):

        page.evaluate(
            "window.scrollTo(0, document.body.scrollHeight)"
        )

        page.wait_for_timeout(3000)
    #||

with sync_playwright() as playwright:

    if SAVE_NEW_PROFILE:
        login(playwright)

    download_group_files(playwright)
