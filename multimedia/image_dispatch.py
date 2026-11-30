"""Private host dispatcher. Never give the web process Docker access."""
import hashlib
import json
import re
from uuid import uuid4
from backend.services.media_bounded_process import bounded_run
from backend.services.media_container_cleanup import ensure_removed
from workers.processing_image import frame, MAX_BYTES, MAX_SOURCE
from . import attachment_processing as attachments


def _run(image, mode, payload, limit):
    name = 'vision-processing-' + uuid4().hex
    command = ['docker', 'run', '--rm', '--name', name, '--pull', 'never', '-i',
               '--network', 'none', '--user', '10001:10001', '--read-only',
               '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges:true',
               '--memory', '768m', '--memory-swap', '768m', '--cpus', '1',
               '--pids-limit', '64', '--tmpfs', '/tmp:rw,noexec,nosuid,nodev,size=32m',
               '--entrypoint', 'python', image, '-m', 'workers.processing_image', mode]
    try:
        return bounded_run(command, payload, 90, limit=limit)
    finally:
        ensure_removed(name)


def execute_claim(con, job, lease, *, image):
    """Process a private claim; on any error leave reconciliation to the trusted supervisor."""
    if type(image) is not str or not re.fullmatch(r'sha256:[0-9a-f]{64}', image):
        raise ValueError('Pinned local image ID required')
    mime, data, spec = attachments.read_for_worker(con, job, lease)
    if len(data) > MAX_SOURCE:
        raise ValueError('Source too large')
    output = _run(image, 'transform', frame({'mime': mime, 'request': spec}, data), MAX_BYTES)
    if not 0 < len(output) <= MAX_BYTES:
        raise ValueError('Invalid output')
    output_mime = 'image/' + spec['format']
    report = json.loads(_run(image, 'verify', frame({'mime': output_mime, 'request': spec}, output), 4096))
    if type(report) is not dict or report.get('mime') != output_mime or report.get('sha256') != hashlib.sha256(output).hexdigest() or report.get('size') != len(output):
        raise ValueError('Independent verification mismatch')
    return attachments.publish(con, job, lease, output, report)
