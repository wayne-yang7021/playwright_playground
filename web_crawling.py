import re
from playwright.sync_api import Playwright, sync_playwright, expect


def run(playwright: Playwright) -> None:
    browser = playwright.chromium.launch(headless=False)
    context = browser.new_context()
    page = context.new_page()
    page.goto("https://hackmd.io/zh")
    page.get_by_role("navigation").get_by_role("link", name="部落格").click()
    page.get_by_role("link", name="Edit music sheet with HackMD").click()
    page.get_by_role("heading", name="Edit music sheet with HackMD").click()
    page.get_by_role("heading", name="Taiwanese musician edit sheet").click()
    page.get_by_text("Taiwanese musician edit sheet music with HackMD Experience with HackMD HackMD").click()

    # ---------------------
    # context.close()
    # browser.close()


with sync_playwright() as playwright:
    run(playwright)
