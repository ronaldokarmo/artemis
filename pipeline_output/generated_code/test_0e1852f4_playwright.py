"""
Auto-generated Playwright Python test: Web Test - Example.com Login
Generated at: 2026-12-15T22:44:29.299268
TestSpec ID: 0e1852f4
"""

import asyncio
from playwright.async_api import async_playwright, expect


async def test_web_test_example_com_login():
    """Teste web simples com Playwright"""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            viewport={"width": 1280, "height": 720}
        )
        page = await context.new_page()

        # Step 1: que navegar para "https://example.com"
        await page.click("text="https://example.com"")

        # Step 2: clicar no link "More information..."
        await page.click("text="More information..."")

        # Step 3: a URL deve conter "iana.org"
        await page.click("text="iana.org"")

        await context.close()
        await browser.close()


if __name__ == "__main__":
    asyncio.run(test_web_test_example_com_login())