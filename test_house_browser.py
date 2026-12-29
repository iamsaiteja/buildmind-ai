"""Verify the actual house studio UI with synthetic site dimensions only."""
from playwright.sync_api import expect
import io
from PIL import Image

def check_house(page,site):
    page.route("https://raw.githubusercontent.com/iamsaiteja/buildmind-ai/market-data/**",lambda route:route.abort())
    page.goto(site+"/static/house.html",wait_until="domcontentloaded")
    expect(page.locator("#plot-area")).to_have_text("1,200 sq ft")
    expect(page.locator("#footprint")).to_have_text("792 sq ft")
    expect(page.locator("#build-cost")).to_have_text("₹14,25,600")
    assert page.locator("#house-scene polygon").count()>5
    initial=page.locator("#house-scene").inner_html()
    page.click("#rotate-right")
    assert page.locator("#house-scene").inner_html()!=initial
    page.click("[data-view=plan]")
    expect(page.locator("#house-scene")).to_contain_text("Bedroom 1")
    page.click("summary:has-text('Adjust room layout')")
    page.fill("[name=livingDepth]","11")
    page.click("#design-form .primary")
    expect(page.locator("#rooms-grid")).to_contain_text("24 × 11 ft")
    page.fill("#brief","40 x 50 ft, 2 floors, 3 BHK")
    page.click("#apply-brief")
    expect(page.locator("[name=plotW]")).to_have_value("40")
    expect(page.locator("[name=floors]")).to_have_value("2")
    page.click("#design-form .primary")
    expect(page.locator("#total-area")).to_have_text("2,924 sq ft")
    expect(page.locator("#rooms-grid")).to_contain_text("Bedroom 3")
    page.click("[data-view=inside]")
    expect(page.locator("#scene-caption")).to_contain_text("illustrative open-roof")
    page.select_option("#floor-view","1")
    expect(page.locator("#scene-caption")).to_contain_text("Floor 2")
    expect(page.locator("#market-date")).to_contain_text("2026-12-29")
    page.select_option("#cement-sku",index=1)
    expect(page.locator("#material-total")).to_contain_text("1/3 selected")
    img=io.BytesIO();Image.new("RGB",(40,40),"white").save(img,"PNG")
    page.set_input_files("#reference",dict(name="test.png",mimeType="image/png",buffer=img.getvalue()))
    expect(page.locator("#reference-preview")).to_be_visible()
    expect(page.locator("#reference-text")).to_contain_text("does not establish scale")
    page.click("#remove-reference")
    expect(page.locator("#reference-preview")).to_be_hidden()
    with page.expect_download() as download:page.click("#report")
    content=download.value.path().read_text()
    assert "2924" in content and "Not an engineering drawing" in content
    assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
    print("PASS: live house concept, rotating 3D, plan, room edit, text input, image reference, material price, CSV and mobile")
