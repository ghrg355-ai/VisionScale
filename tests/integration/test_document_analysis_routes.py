from app import app
def test_document_analysis_routes():
    expected={"authorize-analysis":"authorize_attachment_analysis","revoke-analysis":"revoke_attachment_analysis","analyze":"analyze_attachment_document"}
    for suffix,endpoint in expected.items():
        rules=[r for r in app.url_map.iter_rules() if r.rule=="/api/attachments/<aid>/"+suffix and "POST" in r.methods]
        assert len(rules)==1
        assert rules[0].endpoint==endpoint
