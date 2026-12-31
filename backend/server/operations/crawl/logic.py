import json, re, time, ipaddress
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
        disp = f"[{host}]" if ":" in host else host
        netloc = disp
        if port and not ((p.scheme.lower() == "http" and port == 80) or (p.scheme.lower() == "https" and port == 443)):
            netloc = f"{disp}:{port}"
        path = p.path or "/"
        return urlunparse((p.scheme.lower(), netloc, path, p.params, p.query, ""))
    except Exception:
        return None

def _validate(raw):
    # returns (start_url_for_error, reason_or_None, normalized_or_None)
    try:
        if raw is None or not isinstance(raw, str):
            return None, "url is missing or empty", None
        if raw == "" or raw.strip() == "":
            return raw, "url is missing or empty", None
        if any(ord(c) <= 0x20 or ord(c) == 0x7f for c in raw):
            return raw, "contains spaces or control characters", None
        # backslash in scheme/authority: check up to first /,?,# after scheme separator if present, else up to first /,?,#
        # Reject any backslash before path start
        _auth_end = len(raw)
        _idx = raw.find("://")
        _search_from = _idx + 3 if _idx != -1 else 0
        for _ch in ("/", "?", "#"):
            _j = raw.find(_ch, _search_from)
            if _j != -1:
                _auth_end = min(_auth_end, _j)
        if "\\" in raw[:_auth_end] or "\\" in raw[:_search_from]:
            return raw, "malformed scheme separator", None
        try:
            p = urlparse(raw)
        except ValueError:
            return raw, "malformed bracketed host", None
        except Exception:
            return raw, "url is malformed", None
        scheme = (p.scheme or "").lower()
        if scheme == "":
            return raw, "missing scheme", None
        if scheme not in ("http", "https"):
            return raw, "scheme must be http or https", None
        # scheme separator must be ://
        if raw[:len(scheme)+3].lower() != scheme + "://":
            return raw, "malformed scheme separator", None
        if not p.netloc:
            return raw, "missing host", None
        # hostname / port access may raise ValueError
        try:
            host = p.hostname
            port = p.port
        except ValueError as e:
            msg = str(e).lower()
            if "port" in msg:
                return raw, "invalid port", None
            return raw, "malformed bracketed host", None
        except Exception:
            return raw, "url is malformed", None
        if not host:
            return raw, "missing host", None
        # port validation
        hostport = p.netloc.rsplit("@", 1)[-1]
        is_bracketed = hostport.startswith("[")
        port_str = None
        if is_bracketed:
            # bracket checks below, port_str extracted there
            pass
        elif ":" in hostport:
            port_str = hostport.rsplit(":", 1)[-1]
        if port_str is not None:
            if port_str == "" or not port_str.isdigit():
                return raw, "invalid port", None
        if port is not None:
            try:
                if not (1 <= int(port) <= 65535):
                    return raw, "invalid port", None
            except Exception:
                return raw, "invalid port", None
        # bracket validation
        if "[" in hostport or "]" in hostport:
            if hostport.count("[") != 1 or hostport.count("]") != 1:
                return raw, "malformed bracketed host", None
            m = re.match(r"^\[([^\]]*)\](?::(.*))?$", hostport)
            if not m:
                return raw, "malformed bracketed host", None
            inside = m.group(1)
            pstr = m.group(2)
            if not inside:
                return raw, "malformed bracketed host", None
            if pstr is not None:
                if pstr == "" or not pstr.isdigit():
                    return raw, "invalid port", None
                try:
                    if not (1 <= int(pstr) <= 65535):
                        return raw, "invalid port", None
                except Exception:
                    return raw, "invalid port", None
            try:
                ipaddress.IPv6Address(inside)
            except Exception:
                return raw, "malformed bracketed host", None
            # hostname should equal inside lowercased
            if (host or "").lower() != inside.lower():
                return raw, "malformed bracketed host", None
        else:
            # non-bracketed host validation
            h = host.lower()
            if len(h) > 253:
                return raw, "invalid host", None
            core = h[:-1] if h.endswith(".") else h
            if not core or core.endswith(".") or core.startswith("."):
                return raw, "invalid host", None
            if len(core) > 253:
                return raw, "invalid host", None
            labels = core.split(".")
            for lab in labels:
                if lab == "":
                    return raw, "invalid host", None
                if len(lab) > 63:
                    return raw, "invalid host", None
                if lab.startswith("-") or lab.endswith("-"):
                    return raw, "invalid host", None
                if not re.match(r"^[a-z0-9-]+$", lab):
                    return raw, "invalid host", None
            if len(labels) == 4 and all(l.isdigit() for l in labels):
                try:
                    ipaddress.IPv4Address(core)
                except Exception:
                    return raw, "invalid host", None
        norm = _norm(raw)
        if not norm:
            return raw, "invalid host", None
        return raw, None, norm
    except Exception:
        return (raw if isinstance(raw, str) else None), "url is malformed", None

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
    try:
        start_url_resp, reason, start = _validate(raw)
    except Exception:
        reason, start = "url is malformed", None
        start_url_resp = raw if isinstance(raw, str) else None
    if reason or not start:
        return {"success": False, "error": f"Invalid URL: {reason or 'url is malformed'}", "start_url": raw if isinstance(raw, str) else None, "pages": [], "page_count": 0, "warnings": []}
    warnings = []; pages = []; seen = {start}; host = _host(start)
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
