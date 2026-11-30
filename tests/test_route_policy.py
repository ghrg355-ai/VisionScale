import pytest
from security.route_policy import route_allowed


@pytest.mark.parametrize('endpoint,rule,method', [
    ('login_page', '/login', 'GET'),
    ('login', '/api/auth/login', 'POST'),
    ('healthz', '/healthz', 'GET'),
    ('static', '/static/<path:filename>', 'HEAD'),
    ('pwa_icon', '/static/shared/pwa/icon-<int:size>.png', 'GET'),
    ('vision_service_worker', '/vision-sw.js', 'GET'),
    ('hierarchy_service_proposal', '/api/internal/ai/proposals', 'POST'),
    ('hierarchy_execute', '/api/internal/ai/execute/<int:aid>', 'POST'),
    ('media_previews.retrieve', '/api/media/previews/<preview_id>', 'GET'),
])
def test_exact_exceptions(endpoint, rule, method):
    assert route_allowed(endpoint, rule, method)
    assert route_allowed(endpoint, rule, 'OPTIONS')
    assert not route_allowed(endpoint, rule + '/extra', method)
    assert not route_allowed(endpoint + '_other', rule, method)
    assert not route_allowed(endpoint, rule, 'DELETE')


@pytest.mark.parametrize('protected', [True, False])
@pytest.mark.parametrize('endpoint,rule', [
    ('register', '/api/auth/register'),
    ('establish', '/api/media/session'),
    ('media_public_session.new_route', '/future-public'),
])
def test_retired_routes_denied(endpoint, rule, protected):
    assert not route_allowed(endpoint, rule, 'POST', protected)


def test_default_deny():
    assert not route_allowed('unknown', '/api/future', 'GET')
    assert not route_allowed('unknown', '/api/future', 'GET', 'yes')
    assert route_allowed('unknown', '/api/future', 'GET', True)
