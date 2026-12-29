"""Exercise all public panels with only synthetic fixtures."""

import io
import os
from playwright.sync_api import sync_playwright, expect
from PIL import Image, ImageDraw
from test_boq_browser import check_boq
from test_house_browser import check_house

site = os.getenv("SITE", "http://127.0.0.1:8080").rstrip("/")
expect.set_options(timeout=90000)
with sync_playwright() as pw:
    browser = pw.chromium.launch(
        channel="chrome",
        args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"],
    )
    page = browser.new_page(
        viewport={"width": 375, "height": 812}, is_mobile=True, has_touch=True
    )
    page.set_default_timeout(95000)
    page.goto(site, wait_until="domcontentloaded")
    expect(page.locator("#amount")).to_have_text("₹22,06,700")
    assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
    page.fill("[name=area]", "2400")
    expect(page.locator("#amount")).to_contain_text("₹44,13,")
    with page.expect_download() as csv:
        page.click("#export")
    assert "Total INR" in csv.value.path().read_text()
    print("PASS: budget, mobile width and export")
    expect(page.locator("#boq")).to_contain_text("1008")
    page.click("[data-tab=mixlab]")
    page.click("#concrete button")
    expect(page.locator("#mpa")).to_contain_text("MPa")
    assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
    print("PASS: bill, concrete, SHAP")
    page.click("[data-tab=docs]")
    page.click("#example")
    page.click("#textform .primary")
    expect(page.locator("#label")).to_have_text("Invoice")
    print("PASS: invoice")
    page.click("[data-tab=photo]")
    img = Image.new("RGB", (480, 400), "lightgray")
    ImageDraw.Draw(img).line(
        [(120, 40), (185, 90), (165, 135), (185, 172)], fill="black", width=3
    )
    b = io.BytesIO()
    img.save(b, "PNG")
    page.set_input_files(
        "#image", dict(name="line.png", mimeType="image/png", buffer=b.getvalue())
    )
    for task in ["cracks", "helmets", "segment"]:
        page.select_option("#task", task)
        with page.expect_response(
            lambda r: r.url.endswith("/api/vision/" + task)
        ) as result:
            page.click("#scan button")
        assert result.value.ok, result.value.status
        if task == "cracks":
            assert result.value.json()["hits"]
        expect(page.locator("#preview")).to_be_visible()
        print("PASS:", task, "inference")
    page.click("summary:has-text('Live helmet')")
    page.click("#monitor")
    expect(page.locator("#frame")).to_be_visible()
    page.click("#monitor")
    expect(page.locator("#frame")).to_be_hidden()
    print("PASS: simulated camera start, inference and stop")
    page.goto(site + "/lab/", wait_until="domcontentloaded")
    expect(page.get_by_text("Model lab", exact=True).first).to_be_visible()
    expect(page.get_by_text("2.97%", exact=True).first).to_be_visible()
    print("PASS: dashboard")
    # Validate the packaged snapshot and client calculation without external network.
    page.route("https://raw.githubusercontent.com/iamsaiteja/buildmind-ai/market-data/**", lambda route: route.abort())
    page.route("https://www.openstreetmap.org/**", lambda route: route.abort())
    page.goto(site + "/static/market.html", wait_until="domcontentloaded")
    expect(page.locator("#fresh")).to_contain_text("530 variants")
    page.select_option("#cat", "Cement")
    page.fill("#query", "Bangur PPC")
    expect(page.locator("#rows")).to_contain_text("₹235")
    page.get_by_role("button", name="Add", exact=True).first.click()
    page.locator("#basket input").fill("100")
    page.locator("#basket input").press("Tab")
    expect(page.locator("#total")).to_have_text("₹23,500")
    expect(page.locator("#changes")).to_contain_text("127 unchanged")
    assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
    print("PASS: market snapshot, price comparison, mobile layout and customer budget")
    check_boq(page, site)
    check_house(page, site)
    browser.close()
