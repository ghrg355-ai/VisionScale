"""Cross-engine browser regression against an ephemeral local Flask server."""
import io, os, tempfile, threading, json
from contextlib import closing
from PIL import Image, ImageDraw, ImageFont
from unittest.mock import patch
from hashlib import sha256
from werkzeug.http import parse_options_header
from werkzeug.serving import make_server
from werkzeug.security import generate_password_hash
from app import app,db
from security.admin_hierarchy import auto_proposal,dispatch_approved
from playwright.sync_api import sync_playwright,expect

def verify_workspace(device_name, engine='chromium'):
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"VISION_DB":tmp+"/db","VISION_LOCAL_HTTP":"1"}):
        with closing(db()) as con, con:
            con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",(generate_password_hash("browser-test-password"),))
        c=app.test_client()
        h={"X-Vision-Request":"1"}
        assert c.post("/api/auth/login",json={"username":"admin","password":"browser-test-password"},headers=h).status_code==200
        cid=c.post("/api/conversations",json={"title":"Browser workspace"},headers=h).get_json()["id"]
        assert c.patch("/api/administration/ai",json={"enabled":True,"permissions":{"diagnostics":True}},headers=h).status_code==200
        with closing(db()) as con, con:
            con.execute("UPDATE departments SET enabled=1 WHERE name='Communication'")
            for rid in ("browser-approve","browser-reject"):
                output=json.dumps({"capability":"diagnostics","instruction":rid})
                con.execute("INSERT INTO communications(request_id,prompt,response,department,model,status,duration_ms) VALUES (?,'Check',?,'Communication','test','ok',1)",(rid,output))
                con.execute("INSERT INTO conversation_messages VALUES (?,?)",(cid,rid))
                auto_proposal(con,cid,1,rid,output)
        server=make_server("127.0.0.1",0,app,threaded=True)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        base="http://127.0.0.1:"+str(server.server_port)
        try:
            with sync_playwright() as p:
                browser=getattr(p, engine).launch()
                settings = p.devices[device_name] if device_name else {"viewport": {"width": 1440, "height": 900}}
                page = browser.new_page(**settings)
                assert page.evaluate("matchMedia('(pointer: coarse)').matches") == bool(device_name)
                page.goto(base+"/login")
                page.locator("#u").fill("admin")
                page.locator("#p").fill("browser-test-password")
                page.get_by_role("button",name="Login").click()
                page.wait_for_url(base+"/")
                def verify_accessibility():
                    expect(page.get_by_role("heading", level=1)).to_have_count(1)
                    expect(page.get_by_role("main")).to_have_count(1)
                    skip = page.get_by_role("link", name="Skip to main content")
                    skip.focus()
                    expect(skip).to_be_focused()
                    page.keyboard.press("Enter")
                    expect(page.locator("#main-content")).to_be_focused()
                    if device_name:
                        toggle = page.locator("#mobile-nav-toggle")
                        expect(toggle).to_be_visible()
                        toggle.click()
                        expect(toggle).to_have_attribute("aria-expanded", "false")
                        expect(page.locator("#mobile-nav-panel")).to_be_hidden()
                        toggle.focus()
                        page.keyboard.press("Enter")
                        expect(toggle).to_have_attribute("aria-expanded", "true")
                        panel = page.locator("#mobile-nav-panel")
                        expect(panel).to_be_visible()
                        target = panel.locator("a, button").first
                        target.focus()
                        expect(target).to_be_focused()
                        page.keyboard.press("Escape")
                        expect(toggle).to_have_attribute("aria-expanded", "false")
                        expect(panel).to_be_hidden()
                        expect(toggle).to_be_focused()
                        toggle.tap()
                        expect(toggle).to_have_attribute("aria-expanded", "true")
                        expect(panel).to_be_visible()
                        bounds = toggle.bounding_box()
                        assert bounds and bounds["height"] >= 44
                def verify_responsive_layout():
                    original = page.viewport_size
                    try:
                        for width, height in ((320, 640), (390, 844), (844, 390), (768, 1024), (1440, 900), (1920, 1080)):
                            page.set_viewport_size({"width": width, "height": height})
                            page.wait_for_function("""() => document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1""")
                            expect(page.locator("#main-content")).to_be_visible()
                            assert page.evaluate("document.documentElement.clientWidth") > 0
                    finally:
                        page.set_viewport_size(original)
                verify_responsive_layout()
                verify_accessibility()
                manifest = page.request.get(base + "/static/shared/pwa/manifest.webmanifest")
                assert manifest.ok and manifest.json()["scope"] == "/"
                worker = page.request.get(base + "/vision-sw.js")
                assert worker.ok and worker.headers.get("service-worker-allowed") == "/"
                assert "no-store" in worker.headers.get("cache-control", "")
                # Verify cancellation and rejection of external URLs without network traffic.
                network = page.evaluate("""async () => {
                    const controller = new AbortController();
                    controller.abort();
                    let cancelled = false, blocked = false;
                    try { await window.VisionScaleNetwork.read('/healthz', {signal: controller.signal}); }
                    catch (e) { cancelled = e.name === 'AbortError'; }
                    try { await window.VisionScaleNetwork.read('https://example.invalid/'); }
                    catch (e) { blocked = e instanceof TypeError; }
                    const response = await window.VisionScaleNetwork.read('/healthz');
                    return {cancelled, blocked, status: response.status};
                }""")
                assert network == {"cancelled": True, "blocked": True, "status": 200}
                def verify_capabilities():
                    page.wait_for_function("!!window.VisionScaleCapabilities")
                    state = page.evaluate("window.VisionScaleCapabilities.current()")
                    assert all(type(value) is bool for value in state.values())
                    assert state["fileAPI"] and state["webAssembly"]
                    result = page.evaluate("""async () => {
                        const adapter = window.VisionScaleProcessing;
                        let gpuCalls = 0;
                        const result = await adapter.run({
                            preferGPU: false, cpu: () => 42,
                            gpu: () => { gpuCalls++; throw new Error('GPU disabled'); }
                        });
                        const cpuOnly = await adapter.run({cpu: () => 'fallback'});
                        let rejected = false;
                        try { await adapter.run({}); } catch (e) { rejected = e instanceof TypeError; }
                        return {result, cpuOnly, gpuCalls, rejected};
                    }""")
                    assert result["result"] == {"backend": "cpu", "fallback": "gpu-not-requested", "value": 42}
                    assert result["cpuOnly"]["value"] == "fallback"
                    assert result["gpuCalls"] == 0 and result["rejected"] is True
                    workload = page.evaluate("""async () => {
                        const scheduler = window.VisionScaleWorkload;
                        const values = await scheduler.processItems([1, 2, 3], n => n * 2);
                        const controller = new AbortController();
                        controller.abort();
                        let cancelled = false;
                        try {
                            await scheduler.processItems([1], () => { throw Error('unexpected'); }, {signal: controller.signal});
                        } catch (e) { cancelled = e.name === 'AbortError'; }
                        return {values, cancelled, profile: scheduler.profile()};
                    }""")
                    assert workload["values"] == [2, 4, 6]
                    assert workload["cancelled"] is True
                    assert workload["profile"]["concurrency"] in (1, 2)
                    assert page.locator("html").get_attribute("data-touch") == str(state["touch"]).lower()
                    assert page.locator("html").get_attribute("data-online-hint") == str(state["onlineHint"]).lower()
                verify_capabilities()
                page.goto(base+"/assistant")
                management=page.locator("#skill-management")
                expect(management).to_have_count(1)
                management.locator("summary").click()
                expect(page.locator("#skill-management-save")).to_be_disabled()
                with page.expect_response(lambda response: response.url.endswith("/api/research/skill-installations") and response.request.method=="GET") as inventory_response:
                    page.locator("#skill-management-inventory").click()
                assert inventory_response.value.status==200
                expect(page.locator("#skill-management-result")).to_contain_text("installations")
                page.locator("#skill-management-name").fill("missing-browser-skill")
                with page.expect_response(lambda response: response.url.endswith("/api/research/skill-policies/missing-browser-skill")) as missing_response:
                    page.locator("#skill-management-load").click()
                assert missing_response.value.status==409
                expect(page.locator("#skill-management-result")).to_contain_text("unavailable")
                expect(page.locator("#skill-management-save")).to_be_disabled()
                management.locator("summary").click()
                verify_responsive_layout()
                verify_accessibility()
                expect(page.get_by_role("log", name="Conversation messages")).to_have_count(1)
                verify_capabilities()
                page.get_by_role("button",name="Browser workspace",exact=True).click()
                approve=page.locator("#chat-proposals .bubble").filter(has_text="browser-approve")
                reject=page.locator("#chat-proposals .bubble").filter(has_text="browser-reject")
                approve.get_by_role("button",name="Approve diagnostics").click()
                expect(approve).to_contain_text("approved")
                reject.get_by_role("button",name="Reject",exact=True).click()
                expect(reject).to_contain_text("rejected")
                assert dispatch_approved(db)
                expect(approve).to_contain_text("database_ok",timeout=15000)
                page.locator("#attach").click()
                expect(page.locator("#attachment-status")).to_have_text("Ready to upload")
                expect(page.locator("#attachment-file")).to_be_enabled()
                page.locator("#attachment-file").set_input_files({"name":"browser.txt","mimeType":"text/plain","buffer":b"Project ORCHID <script>unsafe</script>"})
                card=page.locator(".attachment-card").filter(has_text="browser.txt")
                expect(card).to_contain_text("Quarantined")
                expect(page.locator("#attachment-progress")).to_have_js_property("value",100)
                card.get_by_role("button",name="Scan attachment").click()
                expect(page.locator("#attachment-status")).to_have_text("Scan: clean",timeout=100000)
                page.locator("#attach").click()
                expect(card).to_contain_text("Scan: clean")
                card.get_by_role("button",name="Inspect and preview").click()
                expect(card.locator("pre")).to_contain_text("<script>unsafe</script>")
                assert card.locator("script").count()==0
                def respond_to_dialog(dialog):
                    if dialog.type == "prompt" and dialog.message.startswith("Format:"):
                        dialog.accept("txt")
                    elif dialog.message == "Document title":
                        dialog.accept("Attachment Analysis")
                    elif dialog.message.startswith("Use local AI"):
                        dialog.dismiss()
                    else:
                        dialog.accept()

                page.on("dialog", respond_to_dialog)
                card.get_by_role("button",name="Authorize analysis").click()
                expect(page.locator("#attachment-status")).to_contain_text("authorized")
                card.get_by_role("button",name="Revoke authorization").click()
                expect(page.locator("#attachment-status")).to_contain_text("revoked")
                with patch("backend.controllers.document_analysis.generate",return_value="ORCHID"):
                    card.get_by_role("button",name="Authorize analysis").click()
                    expect(page.locator("#attachment-status")).to_contain_text("authorized")
                    card.get_by_role("button",name="Summarize").click()
                    expect(card).to_contain_text("Source: browser.txt")
                    card.get_by_role("button",name="Authorize analysis").click()
                    expect(page.locator("#attachment-status")).to_contain_text("authorized")
                    card.get_by_role("textbox",name="Document question").fill("Project code?")
                    card.get_by_role("button",name="Ask question").click()
                    expect(card).to_contain_text("Source: browser.txt")
                    expect(card.get_by_role("button",name="Ask question")).to_be_enabled()
                    expect(card.get_by_role("button",name="Delete attachment")).to_be_enabled()
                page.get_by_role("button", name="Browser workspace", exact=True).click()
                messages = page.locator("#messages")
                expect(messages.get_by_text("ORCHID", exact=True)).to_have_count(2)
                expect(messages.get_by_text("Attachment analysis (SHA-256:", exact=False)).to_have_count(2)
                messages.get_by_role("button", name="Generate document", exact=True).last.click()
                generated_link=messages.get_by_role("link", name="Download Attachment Analysis.txt")
                expect(generated_link).to_be_visible()
                # Reopening the same conversation must not discard a just-created export link.
                page.get_by_role("button", name="Browser workspace", exact=True).click()
                expect(generated_link).to_be_visible()
                with page.expect_download() as analysis_event:
                    generated_link.click()
                assert b"ORCHID" in analysis_event.value.path().read_bytes()
                page.locator("#attach").click()
                expect(card).to_contain_text("Scan: clean")
                card.get_by_role("button",name="Delete attachment").click()
                expect(card).to_have_count(0)
                response=page.request.post(base+"/api/generated-documents",headers=h,data={"conversation_id":cid,"request_id":"browser-approve","format":"txt","title":"Browser Report","confirmed":True})
                assert response.status==201,response.text()
                page.locator("#generated-library").click()
                with page.expect_download() as event:
                    page.locator("#messages .bubble").filter(has_text="Browser Report.txt").get_by_role("link",name="Download",exact=True).click()
                download=event.value
                # WebKit may normalize spaces to underscores in a local save name.
                # Require the exact server filename and digest on every browser.
                doc = response.json()
                assert doc["filename"] == "Browser Report.txt"
                server_download = page.request.get(base+"/api/generated-documents/"+doc["id"]+"/download")
                assert server_download.status == 200
                disposition, parameters = parse_options_header(server_download.headers["content-disposition"])
                assert disposition == "attachment" and parameters["filename"] == doc["filename"]
                expected_names = {doc["filename"]}
                if engine == "webkit":
                    expected_names.add("Browser_Report.txt")
                assert download.suggested_filename in expected_names, (engine, device_name, download.suggested_filename)
                saved = download.path().read_bytes()
                assert saved == server_download.body() and sha256(saved).hexdigest() == doc["sha256"]
                assert b"browser-approve" in saved
                page.locator("#messages .bubble").filter(has_text="Browser Report.txt").get_by_role("button",name="Version history",exact=True).click()
                panel=page.locator(".version-panel")
                expect(panel).to_contain_text("Version 1")
                panel.get_by_role("textbox",name="Revision text").fill("Browser revised ORCHID")
                panel.get_by_role("button",name="Save manual revision").click()
                expect(panel).to_contain_text("Version 2")
                panel.get_by_role("button",name="Compare version 2").click()
                expect(panel.locator("pre")).to_contain_text("Browser revised ORCHID")
                panel.get_by_role("button",name="Restore version 1").click()
                expect(panel).to_contain_text("Version 3")
                with page.expect_download() as revised_event:
                    panel.get_by_role("link",name="Download version 2",exact=True).click()
                assert b"Browser revised ORCHID" in revised_event.value.path().read_bytes()
                page.get_by_role("button", name="Browser workspace", exact=True).click()
                page.locator("#attach").click()
                image = Image.new("RGB", (850, 240), "white")
                drawing = ImageDraw.Draw(image)
                font = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf", 48)
                drawing.text((35, 30), "Project code: ORCHID", fill="black", font=font)
                bengali = ImageFont.truetype(
                    "/usr/share/fonts/truetype/noto/NotoSansBengali-Regular.ttf", 52,
                    layout_engine=ImageFont.Layout.RAQM,
                )
                drawing.text((35, 120), "বাংলা ভাষা", fill="black", font=bengali, language="bn")
                buffer = io.BytesIO()
                image.save(buffer, format="PNG")
                expect(page.locator("#attachment-status")).to_have_text("Ready to upload")
                expect(page.locator("#attachment-file")).to_be_enabled()
                page.locator("#attachment-file").set_input_files({
                    "name": "bilingual.png", "mimeType": "image/png", "buffer": buffer.getvalue(),
                })
                ocr_card = page.locator(".attachment-card").filter(has_text="bilingual.png")
                expect(ocr_card).to_contain_text("Quarantined")
                ocr_card.get_by_role("button", name="Scan attachment").click()
                expect(page.locator("#attachment-status")).to_have_text("Scan: clean", timeout=100000)
                ocr_card.get_by_role("button", name="Inspect and preview").click()
                expect(ocr_card).to_contain_text("Tesseract OCR · Configured languages: English, Bengali")
                expect(ocr_card.locator("pre")).to_contain_text("বাংলা")
                expect(ocr_card.locator("pre")).to_contain_text("ORCHID")
                ocr_card.get_by_role("button", name="Authorize analysis").click()
                expect(page.locator("#attachment-status")).to_contain_text("authorized")
                browser.close()
        finally:
            server.shutdown();thread.join()
if __name__ == "__main__":
    engine = os.environ.get("VISION_BROWSER_ENGINE", "chromium")
    if engine not in {"chromium", "firefox", "webkit"}:
        raise ValueError("Unsupported browser engine")
    devices = {"chromium": (None, "Pixel 7"), "firefox": (None,), "webkit": (None, "iPhone 13")}
    for device in devices[engine]:
        print(f"Verifying the private workspace on {device or 'desktop'} ({engine})", flush=True)
        verify_workspace(device, engine)
