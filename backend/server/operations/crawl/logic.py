import json, re, time
from html.parser import HTMLParser
from urllib.parse import urlparse, urljoin, urlunparse
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser
from urllib.error import HTTPError, URLError

UA = "TitanKronCrawler/1.0 (personal-use crawler)"
MAX_PAGES, MAX_DEPTH, TIMEOUT = 50, 3, 10

def _norm(url):
    try:
        if not url or not isinstance(url, str):
            return None
        url = url.strip()
        if not url or any(ord(c) <= 32 or ord(c) == 127 for c in url):
            return None
        p = urlparse(url)
        if p.scheme.lower() not in ("http", "https") or not p.netloc or not p.hostname:
            return None
        host = p.hostname.lower()
        port = p.port
        netloc = host
        if port and not ((p.scheme.lower() == "http" and port == 80) or (p.scheme.lower() == "https" and port == 443)):
            netloc = f"{host}:{port}"
        path = p.path or "/"
        return urlunparse((p.scheme.lower(), netloc, path, p.params, p.query, ""))
    except Exception:
        return None

def _validate(raw):
    # Returns (start_url_for_response, reason_or_None, normalized_or_None)
    if raw is None:
        return None, "missing URL", None
    if not isinstance(raw, str):
        return None, "URL must be a string", None
    stripped = raw.strip()
    if not stripped:
        return None, "URL is empty", None
    if any(ord(c) <= 32 or ord(c) == 127 for c in stripped):
        return stripped, "URL contains whitespace or control characters", None
    try:
        p = urlparse(stripped)
        scheme = p.scheme.lower()
        host = p.hostname
        port = p.port
    except Exception as e:
        return stripped, f"malformed URL ({e})", None
    if scheme not in ("http", "https"):
        return stripped, "scheme must be http or https", None
    if not p.netloc or not host:
        return stripped, "missing host", None
    labels = host.rstrip(".").split(".")
    if not re.fullmatch(r"[A-Za-z0-9.\-:]+\.?", host) or host.startswith(".") or ".." in host or any(not l or l.startswith("-") or l.endswith("-") for l in labels):
        return stripped, "invalid host", None
    try:
        host.encode("idna")
    except Exception:
        return stripped, "invalid host", None
    if port is not None and not (0 < port <= 65535):
        return stripped, "invalid port", None
    norm = _norm(stripped)
    if not norm:
        return stripped, "malformed URL", None
    return stripped, None, norm

def _host(url):
    try:
        return (urlparse(url).hostname or "").lower()
    except Exception:
        return ""

class _Parser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""; self.meta = {}; self.og = {}; self.twitter = {}
        self.headings = []; self.links = []; self.images = []; self.json_ld = []
        self._in_title = False; self._title_buf = []
        self._heading = None; self._heading_buf = []
        self._link = None; self._link_buf = []
        self._skip = 0; self._main_depth = 0; self._in_body = False
        self._main_text = []; self._body_text = []
        self._ld = None; self._ld_buf = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style", "noscript"):
            self._skip += 1
            if tag == "script" and (a.get("type") or "").lower() == "application/ld+json":
                self._ld = True; self._ld_buf = []
            return
        if tag == "title": self._in_title = True
        elif tag == "meta":
            key = a.get("name") or a.get("property") or a.get("itemprop")
            content = a.get("content")
            if key and content is not None:
                self.meta[key] = content
                lk = key.lower()
                if lk.startswith("og:"): self.og[lk[3:]] = content
                elif lk.startswith("twitter:"): self.twitter[lk[8:]] = content
        elif tag in ("h1", "h2", "h3"):
            self._heading = int(tag[1]); self._heading_buf = []
        elif tag == "a" and a.get("href") is not None:
            self._link = a.get("href"); self._link_buf = []
        elif tag == "img" and a.get("src"):
            self.images.append({"src": a.get("src"), "alt": a.get("alt") or ""})
        elif tag in ("main", "article"): self._main_depth += 1
        elif tag == "body": self._in_body = True
    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript"):
            if tag == "script" and self._ld:
                raw = "".join(self._ld_buf).strip()
                if raw:
                    try: self.json_ld.append(json.loads(raw))
                    except Exception: pass
                self._ld = None
            self._skip = max(0, self._skip - 1); return
        if tag == "title":
            self._in_title = False; self.title = " ".join("".join(self._title_buf).split())
        elif tag in ("h1", "h2", "h3") and self._heading:
            txt = " ".join("".join(self._heading_buf).split())
            if txt: self.headings.append({"level": self._heading, "text": txt})
            self._heading = None
        elif tag == "a" and self._link is not None:
            self.links.append({"text": " ".join("".join(self._link_buf).split()), "href": self._link}); self._link = None
        elif tag in ("main", "article"): self._main_depth = max(0, self._main_depth - 1)
        elif tag == "body": self._in_body = False
    def handle_data(self, data):
        if self._ld: self._ld_buf.append(data); return
        if self._skip: return
        if self._in_title: self._title_buf.append(data)
        if self._heading: self._heading_buf.append(data)
        if self._link is not None: self._link_buf.append(data)
        if self._main_depth: self._main_text.append(data)
        elif self._in_body: self._body_text.append(data)

def _fetch(url, warnings):
    delay = 0.6
    for attempt in range(4):
        try:
            req = Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/xhtml+xml"})
            with urlopen(req, timeout=TIMEOUT) as r:
                ctype = (r.headers.get("Content-Type") or "").lower()
                if ctype and "html" not in ctype and "xhtml" not in ctype:
                    warnings.append(f"Skipped non-HTML {url} ({ctype})"); return None, None, ctype
                body = r.read(2_000_000)
                return r.geturl(), body.decode("utf-8", "replace"), ctype
        except HTTPError as e:
            if e.code == 429 and attempt < 3:
                ra = e.headers.get("Retry-After") if e.headers else None
                try: wait = min(float(ra), 15.0) if ra else delay * (2 ** attempt)
                except Exception: wait = delay * (2 ** attempt)
                warnings.append(f"429 from {url}; backing off {wait:.1f}s (retry {attempt+1})")
                time.sleep(max(wait, 0.6)); continue
            warnings.append(f"HTTP {e.code} for {url}"); return None, None, ""
        except Exception as e:
            warnings.append(f"Failed to fetch {url}: {e}"); return None, None, ""
    return None, None, ""

def handle(inputs, transport):
    try:
        raw = (inputs or {}).get("url") if isinstance(inputs, dict) else None
    except Exception:
        raw = None
    start_url_resp, reason, start = _validate(raw)
    if reason or not start:
        msg = f"Invalid URL: {reason or 'malformed URL'}"
        return {"success": False, "error": msg, "start_url": None, "page_count": 0, "pages": [], "warnings": [msg]}
    warnings = []; pages = []; seen = {start}; host = _host(start)
    # robots.txt
    rp = RobotFileParser(); rp.set_url(urljoin(start, "/robots.txt"))
    try:
        req = Request(rp.url, headers={"User-Agent": UA})
        with urlopen(req, timeout=TIMEOUT) as r:
            rp.parse(r.read().decode("utf-8", "replace").splitlines())
    except Exception as e:
        warnings.append(f"Could not fetch robots.txt for {host}: {e}; proceeding cautiously")
    queue = [(start, 0)]; first = True; start_error = None
    while queue and len(pages) < MAX_PAGES:
        url, depth = queue.pop(0)
        try:
            if not rp.can_fetch(UA, url):
                warnings.append(f"Skipped disallowed by robots.txt: {url}"); continue
        except Exception:
            pass
        if not first: time.sleep(0.6)
        first = False
        final_url, html, _ = _fetch(url, warnings)
        if html is None:
            if not pages and url == start:
                start_error = f"Unreachable or failed start URL: {start}"
            continue
        final = _norm(final_url) or url
        if _host(final) != host:
            warnings.append(f"Skipped redirect to external host: {final}"); continue
        if final != url:
            if final in seen and pages:
                continue
            seen.add(final)
            try:
                if not rp.can_fetch(UA, final):
                    warnings.append(f"Skipped disallowed by robots.txt after redirect: {final}"); continue
            except Exception: pass
        parser = _Parser()
        try: parser.feed(html)
        except Exception as e: warnings.append(f"Parse error for {final}: {e}")
        text_src = parser._main_text if parser._main_text else parser._body_text
        text = re.sub(r"\s+", " ", " ".join(text_src)).strip()[:8000]
        links = []
        for l in parser.links:
            href = urljoin(final, l["href"])
            links.append({"text": l["text"], "href": href})
            if depth < MAX_DEPTH:
                n = _norm(href)
                if n and _host(n) == host and n not in seen:
                    seen.add(n); queue.append((n, depth + 1))
        images = [{"src": urljoin(final, i["src"]), "alt": i["alt"]} for i in parser.images]
        pages.append({"url": final, "title": parser.title, "meta": parser.meta, "description": parser.meta.get("description") or parser.meta.get("og:description") or "", "headings": parser.headings, "text": text, "links": links, "images": images, "json_ld": parser.json_ld, "open_graph": parser.og, "twitter_card": parser.twitter})
    if not pages:
        return {"success": False, "page_count": 0, "pages": [], "warnings": warnings, "error": start_error or f"Unreachable start URL: {start}", "start_url": start}
    return {"success": True, "page_count": len(pages), "pages": pages, "warnings": warnings, "error": None, "start_url": start}
