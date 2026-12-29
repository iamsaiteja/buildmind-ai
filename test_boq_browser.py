"""Browser smoke test, synthetic client records only."""
import io
import zipfile
from xml.sax.saxutils import escape
from playwright.sync_api import expect

def workbook(formula=False):
    rows = [
        ["product", "variant", "unit", "quantity", "quoted_rate"],
        ["Bangur PPC Cement", "50 KG", "bag", "100", "260"],
        ["Sand", "River sand", "tonne", "10", "1500"],
    ]
    def cell(value, col, row):
        name=f"{chr(65+col)}{row}"
        if row>1 and col>=3:
            return f'<c r="{name}">'+('<f>1+1</f>' if formula else '')+f'<v>{value}</v></c>'
        return f'<c r="{name}" t="inlineStr"><is><t>{escape(value)}</t></is></c>'
    xml=''.join(f'<row r="{i}">'+''.join(cell(s,j,i) for j,s in enumerate(r))+'</row>' for i,r in enumerate(rows,1))
    output=io.BytesIO()
    with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr("xl/workbook.xml",'<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="BOQ" sheetId="1" r:id="rId1"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels",'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr("xl/worksheets/sheet1.xml",'<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'+xml+'</sheetData></worksheet>')
    return output.getvalue()

def check_boq(page, site):
    page.route("https://raw.githubusercontent.com/iamsaiteja/buildmind-ai/market-data/**",lambda route:route.abort())
    page.goto(site+"/static/boq.html",wait_until="domcontentloaded")
    expect(page.locator("#fresh")).to_contain_text("530 catalogue variants")
    assert page.locator("#upload").bounding_box()["y"] < 600
    expect(page.locator("#material-cards")).to_contain_text("Cement")
    page.click("#quick")
    page.fill("#quick-search","Bangur PPC")
    page.locator("#quick-sku").select_option(index=1)
    page.fill("#quick-qty","100")
    page.fill("#quick-quote","260")
    page.click("#add-quick")
    expect(page.locator("#mode")).to_have_text("YOUR MATERIAL LIST")
    expect(page.locator("#v-market")).to_have_text("₹23,500.00")
    page.check("#basis")
    expect(page.locator("#v-diff")).to_have_text("₹2,500.00")
    page.click("#example")
    expect(page.locator("#summary")).to_contain_text("2 matched / 1 unpriced")
    expect(page.locator("#summary")).to_contain_text("Difference withheld")
    page.check("#basis")
    expect(page.locator("#summary")).to_contain_text("₹4,200.00")
    expect(page.locator("#v-diff")).to_have_text("₹4,200.00")
    expect(page.locator("#mode")).to_have_text("SAMPLE DEMO")
    expect(page.locator("#line-cards")).to_contain_text("No exact match")
    assert page.locator("#bar-quote").evaluate("(el)=>parseFloat(el.style.width)") == 100
    assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
    with page.expect_download() as download:
        page.click("#download")
    assert "4200" in download.value.path().read_text()
    page.set_input_files("#file",dict(name="sample.xlsx",mimeType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",buffer=workbook()))
    expect(page.locator("#summary")).to_contain_text("1 matched / 1 unpriced")
    expect(page.locator("#basis")).not_to_be_checked()
    page.check("#basis")
    expect(page.locator("#summary")).to_contain_text("₹2,500.00")
    page.set_input_files("#file",dict(name="bad.xlsx",mimeType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",buffer=workbook(True)))
    expect(page.locator("#msg")).to_contain_text("Formula cells")
    expect(page.locator("#download")).to_be_disabled()
    page.set_input_files("#file",dict(name="sample.csv",mimeType="text/csv",buffer=b"product,variant,unit,quantity,quoted_rate\nBangur PPC Cement,50 KG,bag,100,260"))
    expect(page.locator("#summary")).to_contain_text("1 matched / 0 unpriced")
    page.click("#clear")
    expect(page.locator("#summary")).to_have_text("Load a BOQ to begin.")
    print("PASS: BOQ template, XLSX/CSV upload, price basis, export, formula rejection, mobile layout and clear")
