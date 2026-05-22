from playwright.sync_api import sync_playwright
import os
import time

GROUP_FILES_URL = "https://www.facebook.com/groups/1234061560622696/files/files"

DOWNLOAD_DIR = "downloads"
PROFILE_DIR = "./fb_profile"

# True = re-login and refresh profile
# False = use existing saved login
SAVE_NEW_PROFILE = False
DOWNLOAD_DELAY_S = 5  # seconds between downloads (plain time.sleep, not page timeout)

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

    # Collect file info from GraphQL responses; download after scrolling is done
    pending_files: list[dict] = []
    seen_filenames: set[str] = set()

    def log_response(response):
        try:
            url = response.url
            if "graphql" not in url:
                return

            body = response.text()
            if "group_docs_and_files" not in body:
                return

            data = response.json()
            edges = data["data"]["node"]["group_docs_and_files"]["edges"]
            print(f"[DEBUG] files found in response: {len(edges)}")

            for edge in edges:
                try:
                    node = edge["node"]
                    filename = node["name"]
                    download_url = node["download_url"]

                    if filename in seen_filenames:
                        continue
                    seen_filenames.add(filename)

                    save_path = os.path.join(DOWNLOAD_DIR, filename)
                    if os.path.exists(save_path):
                        print(f"Skipping existing: {filename}")
                        continue

                    pending_files.append({
                        "filename": filename,
                        "download_url": download_url,
                        "save_path": save_path,
                    })
                    print(f"Queued: {filename}")

                except Exception as e:
                    print("[DEBUG] file parse error:", e)

        except Exception as e:
            print("[DEBUG] response hook error:", e)

    page.on("response", log_response)
    page.set_default_timeout(60000)

    print("Opening group files page...")
    page.goto(GROUP_FILES_URL)
    page.wait_for_timeout(5000)

    # Scroll to load all files
    for i in range(30):
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(3000)
        print(f"[scroll {i+1}/30] queued so far: {len(pending_files)}")

    print(f"\nScrolling done. Downloading {len(pending_files)} file(s)...\n")

    # Now download each file — outside the event hook, with proper page cleanup
    for item in pending_files:
        filename = item["filename"]
        download_url = item["download_url"]
        save_path = item["save_path"]

        print(f"Downloading: {filename}")
        download_page = browser.new_page()

        try:
            with download_page.expect_download(timeout=60000) as d:
                try:
                    download_page.goto(download_url, wait_until="domcontentloaded")
                except Exception:
                    pass  # navigation may throw on file:// redirects — that's fine

            download = d.value
            download.save_as(save_path)
            print(f"Saved: {filename}")

        except Exception as e:
            print(f"[ERROR] failed to download {filename}: {e}")

        finally:
            # Always close the download page so pages don't accumulate
            try:
                download_page.close()
            except Exception:
                pass

        # Use plain sleep — no page context needed, can't be cancelled by browser events
        time.sleep(DOWNLOAD_DELAY_S)

    print("\nAll downloads complete.")
    browser.close()


with sync_playwright() as playwright:
    if SAVE_NEW_PROFILE:
        login(playwright)

    download_group_files(playwright)
