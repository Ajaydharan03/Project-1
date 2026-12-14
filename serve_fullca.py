import base64
import http.server
import io
import json
import os
import re
import socket
import socketserver
import threading
import urllib.error
import urllib.request
import uuid

try:
    from PIL import Image
except ImportError:
    Image = None

ROOT = os.path.dirname(os.path.abspath(__file__))
TARGET_FILE = 'FullCa \u2014 Men\u2019s Edit.html'
CF_MODEL = '@cf/black-forest-labs/flux-2-dev'
MAX_BODY_BYTES = 20 * 1024 * 1024  # 20 MB guard for base64 photo + garment payloads
TRYON_FREE_LIMIT = max(1, int(os.environ.get('TRYON_FREE_LIMIT', '3')))
USAGE_FILE = os.environ.get(
    'TRYON_USAGE_FILE',
    os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tryon_usage.json'),
)
_USAGE_LOCK = threading.Lock()


def normalize_device_id(raw_value):
    if not isinstance(raw_value, str):
        return ''
    return re.sub(r'[^a-zA-Z0-9._:-]', '', raw_value.strip())[:80]


def normalize_client_ip(raw_ip):
    ip = (raw_ip or '').split(',', 1)[0].strip()
    if ip in ('::1', '::ffff:127.0.0.1'):
        return '127.0.0.1'
    if ip.startswith('::ffff:'):
        return ip[7:]
    return ip[:64]


def _is_local_ip(ip):
    if not ip:
        return True
    return (
        ip in ('127.0.0.1', '::1', 'localhost')
        or ip.startswith('10.')
        or ip.startswith('192.168.')
        or bool(re.match(r'^172\.(1[6-9]|2\d|3[01])\.', ip))
    )


def _read_usage_store_unlocked():
    try:
        if os.path.isfile(USAGE_FILE):
            with open(USAGE_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if isinstance(data, dict):
                devices = data.get('devices') if isinstance(data.get('devices'), dict) else {}
                ips = data.get('ips') if isinstance(data.get('ips'), dict) else {}
                return {'devices': devices, 'ips': ips}
    except Exception:
        pass
    return {'devices': {}, 'ips': {}}


def _write_usage_store_unlocked(store):
    parent = os.path.dirname(os.path.abspath(USAGE_FILE))
    if parent:
        os.makedirs(parent, exist_ok=True)
    tmp_path = USAGE_FILE + f'.{uuid.uuid4().hex}.tmp'
    with open(tmp_path, 'w', encoding='utf-8') as f:
        json.dump(store, f, indent=2, sort_keys=True)
    os.replace(tmp_path, USAGE_FILE)


def get_tryon_usage(device_id, client_ip):
    dev = normalize_device_id(device_id)
    ip = normalize_client_ip(client_ip)
    with _USAGE_LOCK:
        store = _read_usage_store_unlocked()
        dev_used = int(store['devices'].get(dev, 0)) if dev else 0
        ip_used = int(store['ips'].get(ip, 0)) if ip else 0
        used = max(dev_used, ip_used)
    return {
        'used': used,
        'limit': TRYON_FREE_LIMIT,
        'remaining': max(0, TRYON_FREE_LIMIT - used),
    }


def record_tryon_usage(device_id, client_ip):
    dev = normalize_device_id(device_id)
    ip = normalize_client_ip(client_ip)
    with _USAGE_LOCK:
        store = _read_usage_store_unlocked()
        dev_used = int(store['devices'].get(dev, 0)) if dev else 0
        ip_used = int(store['ips'].get(ip, 0)) if ip else 0
        used = max(dev_used, ip_used) + 1
        if dev:
            store['devices'][dev] = used
        if ip:
            store['ips'][ip] = used
        _write_usage_store_unlocked(store)
    return {
        'used': used,
        'limit': TRYON_FREE_LIMIT,
        'remaining': max(0, TRYON_FREE_LIMIT - used),
    }


def reset_tryon_usage(device_id, client_ip):
    dev = normalize_device_id(device_id)
    ip = normalize_client_ip(client_ip)
    with _USAGE_LOCK:
        store = _read_usage_store_unlocked()
        if dev:
            store['devices'].pop(dev, None)
        if ip:
            store['ips'].pop(ip, None)
        _write_usage_store_unlocked(store)
    return {
        'used': 0,
        'limit': TRYON_FREE_LIMIT,
        'remaining': TRYON_FREE_LIMIT,
    }


def decode_image_payload(raw_value, max_dim=512):
    """Decode a data URL or raw base64 image string to PNG bytes (resized <= max_dim for flux-2-dev)."""
    if not isinstance(raw_value, str) or not raw_value.strip():
        raise ValueError('Image payload must be a non-empty base64 string or data URL.')
    s = raw_value.strip()
    mime = 'image/png'
    b64_part = s
    if s.startswith('data:'):
        m = re.match(r'^data:([^;,]+);base64,(.*)$', s, re.S)
        if not m:
            raise ValueError('Invalid data URL format; expected data:image/...;base64,...')
        mime = m.group(1).strip().lower()
        b64_part = m.group(2).strip()
    try:
        raw_bytes = base64.b64decode(b64_part, validate=False)
    except Exception as exc:
        raise ValueError(f'Invalid base64 image data: {exc}') from exc
    if not raw_bytes:
        raise ValueError('Decoded image payload is empty.')

    if Image is not None:
        try:
            with Image.open(io.BytesIO(raw_bytes)) as img:
                if img.mode not in ('RGB', 'RGBA'):
                    img = img.convert('RGBA' if 'A' in img.getbands() else 'RGB')
                if max_dim and (img.width > max_dim or img.height > max_dim):
                    img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
                buf = io.BytesIO()
                img.save(buf, format='PNG', optimize=True)
                return buf.getvalue(), 'image/png', 'png'
        except Exception:
            pass

    ext = 'jpg' if 'jpeg' in mime or 'jpg' in mime else ('webp' if 'webp' in mime else 'png')
    return raw_bytes, mime, ext


def build_multipart_body(fields, files):
    """Build an RFC 2046 multipart/form-data payload using only Python stdlib."""
    boundary = f'----FullCaBoundary{uuid.uuid4().hex}'
    parts = []
    for name, value in fields:
        parts.append(
            f'--{boundary}\r\n'
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
            f'{value}\r\n'.encode('utf-8')
        )
    for name, filename, content_type, data in files:
        header = (
            f'--{boundary}\r\n'
            f'Content-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'
            f'Content-Type: {content_type}\r\n\r\n'
        ).encode('utf-8')
        parts.append(header + data + b'\r\n')
    parts.append(f'--{boundary}--\r\n'.encode('utf-8'))
    body = b''.join(parts)
    return body, f'multipart/form-data; boundary={boundary}'


def call_cloudflare_tryon(payload):
    """Forward try-on request to Cloudflare Workers AI REST API using env credentials."""
    account_id = os.environ.get('CF_ACCOUNT_ID', '').strip()
    api_token = os.environ.get('CF_API_TOKEN', '').strip()
    if not account_id or not api_token:
        return 500, {
            'error': 'Missing CF_ACCOUNT_ID or CF_API_TOKEN environment variables on server.'
        }

    person_raw = payload.get('personImage') or payload.get('person_image') or payload.get('input_image_0')
    garment_raw = payload.get('garmentImage') or payload.get('garment_image') or payload.get('input_image_1')
    if not person_raw or not garment_raw:
        return 400, {
            'error': 'Both personImage (input_image_0) and garmentImage (input_image_1) are required.'
        }

    prompt = str(
        payload.get('prompt')
        or 'Photorealistic editorial studio photograph of the person in input_image_0 wearing the garment from input_image_1, preserving face, pose, body proportions, and realistic fabric drape.'
    ).strip()
    width = str(int(payload.get('width') or 768))
    height = str(int(payload.get('height') or 1024))
    steps = str(max(4, min(50, int(payload.get('steps') or 25))))

    try:
        p_bytes, p_mime, p_ext = decode_image_payload(person_raw, max_dim=512)
        g_bytes, g_mime, g_ext = decode_image_payload(garment_raw, max_dim=512)
        files = [
            ('input_image_0', f'person.{p_ext}', p_mime, p_bytes),
            ('input_image_1', f'garment.{g_ext}', g_mime, g_bytes),
        ]
        extra = payload.get('extraImages') or []
        for idx, extra_key in enumerate(('input_image_2', 'input_image_3'), start=2):
            extra_raw = payload.get(extra_key) or (extra[idx - 2] if isinstance(extra, list) and len(extra) > idx - 2 else None)
            if extra_raw:
                e_bytes, e_mime, e_ext = decode_image_payload(extra_raw, max_dim=512)
                files.append((extra_key, f'garment_{idx}.{e_ext}', e_mime, e_bytes))
    except ValueError as exc:
        return 400, {'error': str(exc)}

    fields = [
        ('prompt', prompt),
        ('width', width),
        ('height', height),
        ('steps', steps),
    ]
    body, content_type = build_multipart_body(fields, files)
    url = f'https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{CF_MODEL}'
    req = urllib.request.Request(
        url,
        data=body,
        method='POST',
        headers={
            'Authorization': f'Bearer {api_token}',
            'Content-Type': content_type,
        },
    )

    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            resp_ctype = (resp.headers.get('Content-Type') or '').lower()
            raw = resp.read()
            if resp_ctype.startswith('image/'):
                out_mime = resp_ctype.split(';', 1)[0]
                b64 = base64.b64encode(raw).decode('ascii')
                return 200, {'image': f'data:{out_mime};base64,{b64}'}

            parsed = json.loads(raw.decode('utf-8'))
            img_val = (parsed.get('result') or {}).get('image') if isinstance(parsed, dict) else None
            if not img_val and isinstance(parsed, dict):
                img_val = parsed.get('image')
            if not img_val:
                return 502, {'error': 'Cloudflare Workers AI returned no image.', 'details': parsed}
            if not str(img_val).startswith('data:'):
                img_val = f'data:image/png;base64,{img_val}'
            return 200, {'image': img_val}
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode('utf-8', errors='replace')
        try:
            err_json = json.loads(err_body)
        except Exception:
            err_json = err_body
        return exc.code or 502, {
            'error': f'Cloudflare Workers AI error ({exc.code})',
            'details': err_json,
        }
    except Exception as exc:
        return 502, {'error': f'Upstream request failed: {exc}'}


class FullCaHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def _send_cors_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization, X-Device-Id')

    def _get_client_identity(self):
        dev = normalize_device_id(self.headers.get('X-Device-Id', ''))
        fwd = self.headers.get('X-Forwarded-For', '')
        raw_ip = fwd or (self.client_address[0] if self.client_address else '')
        return dev, normalize_client_ip(raw_ip)

    def _send_json(self, status_code, data):
        body = json.dumps(data).encode('utf-8')
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self._send_cors_headers()
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self._send_cors_headers()
        self.send_header('Access-Control-Max-Age', '86400')
        self.send_header('Content-Length', '0')
        self.end_headers()

    def do_GET(self):
        clean = self.path.split('?', 1)[0].split('#', 1)[0].rstrip('/')
        if clean == '/api/tryon/usage':
            dev, ip = self._get_client_identity()
            self._send_json(200, get_tryon_usage(dev, ip))
            return
        lower = clean.lower()
        if (
            lower in ('/tryon_usage.json', '/serve_fullca.py')
            or lower.startswith('/.git')
            or lower.startswith('/.env')
            or lower.endswith('.dev.vars')
            or lower.endswith('.bak')
        ):
            self.send_error(403, 'Forbidden')
            return
        super().do_GET()

    def do_POST(self):
        clean = self.path.split('?', 1)[0].split('#', 1)[0].rstrip('/')
        if clean == '/api/tryon/reset':
            dev, ip = self._get_client_identity()
            if not _is_local_ip(ip):
                self._send_json(403, {'error': 'Reset endpoint is restricted to local testing.'})
                return
            usage = reset_tryon_usage(dev, ip)
            self._send_json(200, {'ok': True, **usage})
            return
        if clean != '/api/tryon':
            self._send_json(404, {'error': 'Not Found'})
            return

        dev, ip = self._get_client_identity()
        usage = get_tryon_usage(dev, ip)
        if usage['used'] >= TRYON_FREE_LIMIT:
            self._send_json(
                429,
                {
                    'error': f'Free limit reached ({usage["used"]} of {TRYON_FREE_LIMIT} tries used). Unlock FullCa Pro for unlimited AI looks.',
                    'code': 'TRYON_LIMIT_REACHED',
                    **usage,
                },
            )
            return

        try:
            content_len = int(self.headers.get('Content-Length', '0'))
        except ValueError:
            self._send_json(400, {'error': 'Invalid Content-Length header.'})
            return

        if content_len <= 0:
            self._send_json(400, {'error': 'Empty request body.'})
            return
        if content_len > MAX_BODY_BYTES:
            self._send_json(413, {'error': 'Request payload too large (max 20 MB).'})
            return

        raw_body = self.rfile.read(content_len)
        try:
            payload = json.loads(raw_body.decode('utf-8'))
            if not isinstance(payload, dict):
                raise ValueError('JSON body must be an object.')
        except Exception as exc:
            self._send_json(400, {'error': f'Invalid JSON body: {exc}'})
            return

        status_code, result = call_cloudflare_tryon(payload)
        if status_code == 200 and isinstance(result, dict) and result.get('image'):
            result['usage'] = record_tryon_usage(dev, ip)
        self._send_json(status_code, result)

    def translate_path(self, path):
        clean = path.split('?', 1)[0].split('#', 1)[0]
        if clean in ('', '/'):
            return os.path.join(ROOT, TARGET_FILE)
        if clean == '/favicon.ico':
            return os.path.join(ROOT, 'icon-192.png')
        return super().translate_path(path)

    def guess_type(self, path):
        if path.endswith('.webmanifest') or path.endswith('manifest.json'):
            return 'application/manifest+json'
        if path.endswith('.js'):
            return 'application/javascript; charset=utf-8'
        return super().guess_type(path)

    def end_headers(self):
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Cache-Control', 'no-store')
        if self.path.split('?', 1)[0].endswith('sw.js'):
            self.send_header('Service-Worker-Allowed', '/')
        super().end_headers()

    def send_head(self):
        range_hdr = self.headers.get('Range')
        if not range_hdr:
            return super().send_head()
        path = self.translate_path(self.path)
        if not os.path.isfile(path):
            return super().send_head()
        m = re.match(r'bytes=(\d*)-(\d*)', range_hdr.strip())
        if not m:
            return super().send_head()
        size = os.path.getsize(path)
        start = int(m.group(1)) if m.group(1) else 0
        end = int(m.group(2)) if m.group(2) else size - 1
        end = min(end, size - 1)
        if start > end or start >= size:
            self.send_error(416, 'Requested Range Not Satisfiable')
            return None
        ctype = self.guess_type(path)
        f = open(path, 'rb')
        f.seek(start)
        self._range_remaining = end - start + 1
        self.send_response(206)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
        self.send_header('Content-Length', str(self._range_remaining))
        self.end_headers()
        return f

    def copyfile(self, source, outputfile):
        rem = getattr(self, '_range_remaining', None)
        if rem is None:
            return super().copyfile(source, outputfile)
        self._range_remaining = None
        bufsize = 64 * 1024
        while rem > 0:
            chunk = source.read(min(bufsize, rem))
            if not chunk:
                break
            outputfile.write(chunk)
            rem -= len(chunk)


class ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def pick_port():
    for port in (8000, 8080, 3000, 5500, 5173):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(('0.0.0.0', port))
                return port
            except OSError:
                continue
    return 0


def main():
    port = pick_port()
    server = ThreadingHTTPServer(('0.0.0.0', port), FullCaHandler)
    actual_port = server.server_address[1]
    print(f'FULLCA_LOCAL_URL=http://localhost:{actual_port}/', flush=True)
    print(f'FULLCA_LAN_URL=http://0.0.0.0:{actual_port}/', flush=True)
    print(f'FULLCA_TRYON_ENDPOINT=http://localhost:{actual_port}/api/tryon', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
