"""
Auto-generated Playwright Python test: Web Test - Example.com Login
Generated at: 2026-12-15T22:56:28.138841
TestSpec ID: fbdba27e
"""

import asyncio
import re
from playwright.async_api import async_playwright, expect


async def test_web_test_example_com_login():
    """Teste web simples com Playwright"""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            viewport={"width": 1280, "height": 720}
        )
        page = await context.new_page()

        # Step 1: navegar para "https://example.com"
        await page.goto("https://example.com")

        # Step 2: clicar no link "Learn more"
        await page.click("text="Learn more"")

        # Step 3: url contém "iana.org"
        # TODO: Add locator for assertion
        await expect(page).to_have_url(re.compile(r".*iana.org.*"))

        await context.close()
        await browser.close()


if __name__ == "__main__":
    asyncio.run(test_web_test_example_com_login())