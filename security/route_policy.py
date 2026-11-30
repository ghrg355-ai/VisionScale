"""Fail closed for routes outside the private application contract."""

# Exceptions have independent authentication or contain no private data.
_EXCEPTIONS = {
    ('login_page', '/login'): {'GET', 'HEAD'},
    ('login', '/api/auth/login'): {'POST'},
    ('healthz', '/healthz'): {'GET', 'HEAD'},
    ('static', '/static/<path:filename>'): {'GET', 'HEAD'},
    ('pwa_icon', '/static/shared/pwa/icon-<int:size>.png'): {'GET', 'HEAD'},
    ('vision_service_worker', '/vision-sw.js'): {'GET', 'HEAD'},
    ('hierarchy_service_proposal', '/api/internal/ai/proposals'): {'POST'},
    ('hierarchy_execute', '/api/internal/ai/execute/<int:aid>'): {'POST'},
    ('media_previews.retrieve', '/api/media/previews/<preview_id>'): {'GET', 'HEAD'},
}


def route_allowed(endpoint, rule, method, admin_protected=False):
    if rule in ('/api/auth/register', '/api/media/session'):
        return False
    if endpoint.startswith('media_public_session.'):
        return False
    if admin_protected is True:
        return True
    allowed = _EXCEPTIONS.get((endpoint, rule))
    return allowed is not None and method in allowed | {'OPTIONS'}
