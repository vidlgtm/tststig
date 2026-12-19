#!/usr/bin/env python3
"""hf.py — قراءة وكتابة ذاكرة handoff على GitHub (بايثون القياسية فقط، بلا تثبيت).

  python3 hf.py read [المشروع] [-n 8] [--copy] [--out ملف]
      يطبع: START + فهرس المهارات + (INDEX إن لم يُذكر مشروع) أو PROJECT + SPEC + DECISIONS + LESSONS + MAP + STATE + آخر n أسطر LOG + تزامن مستودع الكود
      (لا يقرأ الكود ولا refs عمدًا، لتوفير موارد الجلسة)
  python3 hf.py write المسار -m "رسالة" [--force]     المحتوى من stdin ويستبدل الملف
  python3 hf.py write المسار -m "رسالة" --binary --file صورة.png   ملف ثنائي (حتى 50MB)
  python3 hf.py append المسار -m "رسالة"              يضيف stdin في آخر الملف
  python3 hf.py get المسار -o ملف                     ينزّل أي ملف من الذاكرة (صورة مرجعية مثلًا)
  python3 hf.py ls [بادئة المسار]                     يعرض الملفات وأحجامها (الفهرس)
  python3 hf.py find "تعبير" [المشروع] [--case]       يبحث في ملفات الذاكرة ويعرض الأسطر المطابقة فقط
  python3 hf.py pull المسار -o مجلد                   ينزّل مجلدًا كاملًا (مهارة بسكربتاتها مثلًا)
  python3 hf.py rm مسار [مسار ...]                    يحذف ملفات/مجلدات تحت projects/ في commit واحد، بلا نسخ احتياطي
  python3 hf.py drop المشروع [--purge-history]        يحذف مجلد المشروع كله وسطره في INDEX.md، بلا نسخ احتياطي
  python3 hf.py sync المشروع                         يقارن مستودع الكود بآخر حفظ في STATE ويعرض أي commits دخلت بعده
  python3 hf.py upgrade الحساب/المصدر [--yes] [--prune]   ينسخ ملفات النظام فقط من مستودع آخر (معاينة دون --yes)
  python3 hf.py purge-history --yes                   يطوي كل تاريخ git في commit واحد (يمحو آثار المحذوف من التاريخ)

متغيرات البيئة:
  GITHUB_TOKEN   مفتاح GitHub (للكتابة، ولقراءة مستودع خاص). لا يُطبع ولا يُخزَّن.
  HF_REPO        الافتراضي vidlgtm/tststig
  HF_BRANCH      الافتراضي main

أكواد الخروج: 0 نجاح | 1 خطأ عام | 2 مشروع غير موجود | 3 تعارض | 4 مفتاح/صلاحية | 5 شبكة
"""
import argparse, base64, hashlib, json, os, pathlib, platform, re, shutil, subprocess, sys, time
import urllib.error, urllib.parse, urllib.request

for _s in (sys.stdout, sys.stderr, sys.stdin):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

REPO = os.environ.get("HF_REPO", "vidlgtm/tststig")
BRANCH = os.environ.get("HF_BRANCH", "main")
API = os.environ.get("HF_API", "https://api.github.com").rstrip("/")
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("HF_TOKEN") or ""
CACHE = pathlib.Path(os.environ.get("HF_CACHE", ".hf_cache.json"))


def die(msg, code=1):
    print("خطأ: " + msg, file=sys.stderr)
    sys.exit(code)


def call(method, path, body=None, token=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "handoff-hf")
    req.add_header("Cache-Control", "no-cache")
    tk = TOKEN if token is None else token
    if tk:
        req.add_header("Authorization", "Bearer " + tk)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            payload = json.loads(e.read() or b"{}")
        except Exception:
            payload = {}
        return e.code, payload
    except (urllib.error.URLError, OSError) as e:
        die(f"لا اتصال بـ GitHub ({e}). إن كانت الشبكة محجوبة فعّل الوصول إلى api.github.com.", 5)


def explain(status, js, what):
    msg = js.get("message", "") if isinstance(js, dict) else ""
    hints = {
        401: "المفتاح غير صالح أو منتهي.",
        403: "لا صلاحية أو تجاوز حد الطلبات. المفتاح يحتاج Contents: Read and write على هذا المستودع.",
        404: "غير موجود، أو لا صلاحية (المستودع الخاص يحتاج مفتاحًا).",
        409: "تعارض: الملف تغيّر.",
        422: "طلب مرفوض (غالبًا تعارض sha).",
    }
    code = 3 if status in (409, 422) else 4 if status in (401, 403) else 1
    die(f"{what} فشلت [{status}] {msg} {hints.get(status, '')}".strip(), code)


def quote(p):
    return urllib.parse.quote(p, safe="/")


def fetch_raw_contents(path):
    """ملف أكبر من 1MB: الـ API لا يعيده داخل JSON، فنطلبه بصيغة raw."""
    q = f"?ref={urllib.parse.quote(BRANCH)}&t={int(time.time())}"
    req = urllib.request.Request(API + f"/repos/{REPO}/contents/{quote(path)}{q}")
    req.add_header("Accept", "application/vnd.github.raw")
    req.add_header("User-Agent", "handoff-hf")
    if TOKEN:
        req.add_header("Authorization", "Bearer " + TOKEN)
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        die(f"تنزيل {path} فشل [{e.code}]", 4 if e.code in (401, 403) else 1)
    except (urllib.error.URLError, OSError) as e:
        die(f"لا اتصال ({e})", 5)


def get_bytes(path):
    """يرجع (البايتات، sha) أو (None, None) إن لم يوجد الملف."""
    q = f"?ref={urllib.parse.quote(BRANCH)}&t={int(time.time())}"
    st, js = call("GET", f"/repos/{REPO}/contents/{quote(path)}{q}")
    if st == 404:
        return None, None
    if st == 403 and not TOKEN and "rate limit" in str(js.get("message", "")).lower():
        return raw_fallback(path)
    if st != 200 or not isinstance(js, dict) or js.get("type") != "file":
        explain(st, js, "قراءة " + path)
    if js.get("content"):
        return base64.b64decode(js["content"]), js["sha"]
    return fetch_raw_contents(path), js["sha"]


def get_file(path):
    """يرجع (النص، sha) أو (None, None)."""
    raw, sha = get_bytes(path)
    return (raw.decode("utf-8") if raw is not None else None), sha


def raw_fallback(path):
    """قراءة بلا مفتاح عند تجاوز حد الطلبات: من raw (قد يتأخر 5 دقائق)."""
    url = f"https://raw.githubusercontent.com/{REPO}/{urllib.parse.quote(BRANCH)}/{quote(path)}"
    if not _WARNED:
        _WARNED.append(1)
        print("تنبيه: حد طلبات API (عنوان مشترك)؛ قرأت من raw وقد يكون متأخرًا نحو 5 دقائق. "
              "صدّر GITHUB_TOKEN لقراءة لحظية.", file=sys.stderr)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "handoff-hf"}), timeout=30) as r:
            return r.read(), None
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None, None
        die(f"قراءة {path} فشلت [{e.code}]", 1)
    except (urllib.error.URLError, OSError) as e:
        die(f"لا اتصال ({e})", 5)


def load_cache():
    try:
        return json.loads(CACHE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_cache(c):
    try:
        CACHE.write_text(json.dumps(c), encoding="utf-8")
    except Exception:
        pass


def ckey(path):
    return f"{REPO}@{BRANCH}:{path}"


def put(path, data, msg, check=True, force=False):
    if not TOKEN:
        die("لا يوجد مفتاح. صدّر GITHUB_TOKEN ثم أعد المحاولة.", 4)
    raw = data.encode("utf-8") if isinstance(data, str) else data
    if not raw.strip():
        die("المحتوى فارغ؛ رفضت الكتابة حتى لا يُمسح الملف.")
    cache = load_cache()
    _, cur = get_file(path)
    if check and not force:
        if ckey(path) in cache:
            if cache[ckey(path)] != cur:
                die(f"تعارض: {path} تغيّر على GitHub منذ قراءتك له (دردشة أخرى كتبت فيه). "
                    "أعد القراءة بـ read، ثم ادمج (prompts/MERGE.md)، ثم اكتب.", 3)
        elif cur is not None:
            die(f"لم تقرأ {path} في هذه الجلسة. شغّل read أولًا (أو أضف --force إن كنت متأكدًا).", 3)
    body = {"message": msg, "content": base64.b64encode(raw).decode(), "branch": BRANCH}
    if cur:
        body["sha"] = cur
    st, js = call("PUT", f"/repos/{REPO}/contents/{quote(path)}", body)
    if st not in (200, 201):
        explain(st, js, "كتابة " + path)
    cache[ckey(path)] = js["content"]["sha"]
    save_cache(cache)
    print(f"OK {path} commit={js['commit']['sha'][:7]}")


def to_clipboard(text):
    try:
        system = platform.system()
        if system == "Windows":
            subprocess.run(["clip"], input=text.encode("utf-16le"), check=True)
        elif system == "Darwin":
            subprocess.run(["pbcopy"], input=text.encode("utf-8"), check=True)
        else:
            for cmd in (["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "-b", "-i"]):
                if shutil.which(cmd[0]):
                    subprocess.run(cmd, input=text.encode("utf-8"), check=True)
                    return True
            return False
        return True
    except Exception:
        return False


def valid_name(name):
    return bool(re.fullmatch(r"[\w][\w.\-]*", name)) and ".." not in name


def cmd_read(a):
    cache = load_cache()

    def fetch(path, tail=None):
        text, sha = get_file(path)
        if text is None:
            return None
        if sha:
            cache[ckey(path)] = sha
        if tail:
            lines = [l for l in text.splitlines() if l.startswith("- ")]
            text = "\n".join(lines[-tail:])
        return f"===== {path} =====\n{text.strip()}"

    def need(path, tail=None, code=2):
        part = fetch(path, tail)
        if part is None:
            hint = "" if TOKEN else " (إن كان المستودع خاصًا فصدّر GITHUB_TOKEN)"
            die(f"لم أجد {path} في {REPO}@{BRANCH}{hint}", code)
        return part

    parts = [need("prompts/START.md")]
    skills_idx = fetch("skills/INDEX.md")
    if skills_idx:
        parts.append(skills_idx)
    if not a.project:
        idx = fetch("INDEX.md")
        if idx:
            parts.append(idx)
    else:
        if not valid_name(a.project):
            die("اسم مشروع غير صالح.")
        base = f"projects/{a.project}"
        state = fetch(f"{base}/STATE.md")
        if state is None:
            idx, _ = get_file("INDEX.md")
            print((idx or "").strip())
            die(f"المشروع «{a.project}» غير موجود. إن كان جديدًا فاستعمل «مشروع جديد».", 2)
        proj = need(f"{base}/PROJECT.md")
        spec = fetch(f"{base}/SPEC.md")
        dec = fetch(f"{base}/DECISIONS.md")
        les = fetch(f"{base}/LESSONS.md")
        mp = fetch(f"{base}/MAP.md")
        log = fetch(f"{base}/LOG.md", tail=a.n)
        parts += [p for p in (proj, spec, dec, les, mp, state, log) if p]
        sync_txt = sync_report(a.project, state_text=state.split("\n", 1)[1] if state else "", project_text=proj.split("\n", 1)[1])
        parts.append(sync_txt)
        if spec is None:
            print("تنبيه: لا يوجد SPEC.md لهذا المشروع؛ اكتب مسودته قبل أي بناء (START قسم 6).", file=sys.stderr)
    save_cache(cache)
    out = "\n\n".join(parts) + "\n"
    print(out)
    if a.out:
        pathlib.Path(a.out).write_text(out, encoding="utf-8")
    if a.copy:
        print("(نُسخ للحافظة)" if to_clipboard(out) else "(تعذّر النسخ للحافظة؛ انسخ الناتج يدويًا)", file=sys.stderr)


def read_input(a):
    if getattr(a, "file", None):
        return pathlib.Path(a.file).read_text(encoding="utf-8")
    return sys.stdin.read()


MAX_BIN = 50_000_000


def cmd_write(a):
    if a.binary:
        if not a.file:
            die("--binary يحتاج --file.")
        raw = pathlib.Path(a.file).read_bytes()
        if len(raw) > MAX_BIN:
            die(f"الملف {len(raw):,} بايت وهو أكبر من 50MB (حد GitHub الموصى به). خزّنه خارج GitHub وضع رابطه في ملاحظة refs.")
        put(a.path, raw, a.m, check=True, force=a.force)
    else:
        put(a.path, read_input(a), a.m, check=True, force=a.force)


def cmd_get(a):
    raw, _ = get_bytes(a.path)
    if raw is None:
        die(f"لم أجد {a.path}", 2)
    if a.o:
        pathlib.Path(a.o).parent.mkdir(parents=True, exist_ok=True)
        pathlib.Path(a.o).write_bytes(raw)
        print(f"OK {a.path} -> {a.o} ({len(raw):,} بايت)")
    else:
        sys.stdout.buffer.write(raw)


def cmd_append(a):
    add = read_input(a)
    if not add.strip():
        die("لا يوجد نص للإضافة.")
    cur, _ = get_file(a.path)
    new = (cur.rstrip("\n") + "\n" if cur else "") + add.strip("\n") + "\n"
    put(a.path, new, a.m, check=False)


def tree():
    st, js = call("GET", f"/repos/{REPO}/git/trees/{urllib.parse.quote(BRANCH)}?recursive=1&t={int(time.time())}")
    if st != 200 or not isinstance(js, dict) or "tree" not in js:
        explain(st, js, "قراءة شجرة المستودع")
    return [(t["path"], t.get("size", 0)) for t in js["tree"] if t["type"] == "blob"], bool(js.get("truncated"))


def cmd_ls(a):
    items, trunc = tree()
    pre = (a.prefix or "").strip("/")
    shown = [(p, sz) for p, sz in sorted(items) if not pre or p == pre or p.startswith(pre + "/")]
    for p, sz in shown:
        print(f"{sz:>8}  {p}")
    if not shown:
        print("(لا شيء)")
    if trunc:
        print("تنبيه: الشجرة مقتطعة (مستودع كبير).", file=sys.stderr)


def cmd_find(a):
    try:
        rx = re.compile(a.pattern, 0 if a.case else re.IGNORECASE)
    except re.error as e:
        die(f"تعبير بحث غير صالح: {e}")
    if a.project and not valid_name(a.project):
        die("اسم مشروع غير صالح.")
    base = f"projects/{a.project}/" if a.project else "projects/"
    items, _ = tree()
    files = [p for p, sz in sorted(items)
             if p.startswith(base) and "/_template/" not in p and p.endswith((".md", ".txt"))]
    hits = 0
    for p in files:
        text, _ = get_file(p)
        for i, line in enumerate((text or "").splitlines(), 1):
            if rx.search(line):
                print(f"{p}:{i}: {line.strip()[:200]}")
                hits += 1
    if hits == 0:
        print("(لا نتائج)")


def api_json(method, path, body=None):
    st, js = call(method, path, body)
    if st not in (200, 201):
        explain(st, js, f"{method} {path.split('?')[0]}")
    return js


def head_commit():
    js = api_json("GET", f"/repos/{REPO}/git/ref/heads/{urllib.parse.quote(BRANCH)}")
    sha = js["object"]["sha"]
    return sha, api_json("GET", f"/repos/{REPO}/git/commits/{sha}")["tree"]["sha"]


def commit_changes(deletes, updates, message):
    """commit واحد يحذف مسارات ويكتب ملفات (updates: مسار -> بايتات). يرجع sha."""
    if not TOKEN:
        die("لا يوجد مفتاح. صدّر GITHUB_TOKEN ثم أعد المحاولة.", 4)
    head, base_tree = head_commit()
    entries = [{"path": p, "mode": "100644", "type": "blob", "sha": None} for p in deletes]
    for path, data in updates.items():
        blob = api_json("POST", f"/repos/{REPO}/git/blobs",
                        {"content": base64.b64encode(data).decode(), "encoding": "base64"})
        entries.append({"path": path, "mode": "100644", "type": "blob", "sha": blob["sha"]})
    tree_sha = api_json("POST", f"/repos/{REPO}/git/trees", {"base_tree": base_tree, "tree": entries})["sha"]
    commit = api_json("POST", f"/repos/{REPO}/git/commits", {"message": message, "tree": tree_sha, "parents": [head]})
    api_json("PATCH", f"/repos/{REPO}/git/refs/heads/{urllib.parse.quote(BRANCH)}", {"sha": commit["sha"], "force": False})
    cache = load_cache()
    for p in deletes:
        cache.pop(ckey(p), None)
    for p in updates:
        cache.pop(ckey(p), None)
    save_cache(cache)
    return commit["sha"]


def protected(path):
    return (not path.startswith("projects/")) or path == "projects" or path == "projects/_template" \
        or path.startswith("projects/_template/")


def targets_under(paths, items):
    out = set()
    for p in paths:
        p = p.strip("/")
        if not p or ".." in p.split("/"):
            die(f"مسار غير صالح: {p!r}")
        out.update(x for x, _ in items if x == p or x.startswith(p + "/"))
    return sorted(out)


def report_deleted(files, sha):
    print(f"OK حُذف {len(files)} ملفًا في commit {sha[:7]} (بلا نسخة احتياطية):")
    for f in files:
        print("  - " + f)
    print("تنبيه: git يحتفظ بالنسخ القديمة في تاريخه. لمحوها من التاريخ أيضًا: purge-history --yes")


def cmd_rm(a):
    for p in a.paths:
        if protected(p.strip("/")) and not a.force:
            die(f"{p} خارج projects/ أو محمي. الحذف مسموح تحت projects/<م>/ فقط (أو أضف --force).", 1)
    items, trunc = tree()
    if trunc:
        die("الشجرة مقتطعة؛ لا أحذف بناءً على قائمة ناقصة.")
    files = targets_under(a.paths, items)
    if not files:
        print("(لا شيء للحذف)")
        sys.exit(2)
    report_deleted(files, commit_changes(files, {}, a.m or "rm " + " ".join(a.paths)))


def cmd_drop(a):
    name = a.project
    if not valid_name(name) or name == "_template":
        die("اسم مشروع غير صالح.")
    items, trunc = tree()
    if trunc:
        die("الشجرة مقتطعة؛ لا أحذف بناءً على قائمة ناقصة.")
    files = targets_under([f"projects/{name}"], items)
    idx, _ = get_file("INDEX.md")
    updates = {}
    if idx is not None:
        keep = [l for l in idx.splitlines() if not re.match(r"^-\s*" + re.escape(name) + r"\s*\|", l)]
        if len(keep) != len(idx.splitlines()):
            if not any(l.startswith("- ") for l in keep):
                keep.append("- (لا توجد مشاريع بعد)")
            updates["INDEX.md"] = ("\n".join(keep) + "\n").encode("utf-8")
    if not files and not updates:
        print(f"(لا يوجد مشروع باسم {name})")
        sys.exit(2)
    sha = commit_changes(files, updates, f"drop project {name}")
    report_deleted(files, sha)
    if updates:
        print("  - (سطر المشروع من INDEX.md)")
    if a.purge_history:
        purge()


def purge():
    head, tree_sha = head_commit()
    commit = api_json("POST", f"/repos/{REPO}/git/commits", {"message": "Initial commit", "tree": tree_sha, "parents": []})
    api_json("PATCH", f"/repos/{REPO}/git/refs/heads/{urllib.parse.quote(BRANCH)}", {"sha": commit["sha"], "force": True})
    print(f"OK طُوي التاريخ كله في commit واحد {commit['sha'][:7]}.")
    print("تنبيه: GitHub قد يبقي الـ commits القديمة قابلة للوصول بروابطها المباشرة (أو في أي fork/نسخة سبق أخذها) حتى تنظيفها من جهته.")
    print("للمحو التام: احذف المستودع من الإعدادات وأنشئه من جديد، أو راسل دعم GitHub لتنظيف الكاش.")


def cmd_purge(a):
    if not TOKEN:
        die("لا يوجد مفتاح. صدّر GITHUB_TOKEN ثم أعد المحاولة.", 4)
    if not a.yes:
        die("هذا يمحو تاريخ git كله ويستبدله بـ commit واحد (force). أضف --yes للتأكيد.")
    purge()


def cmd_pull(a):
    items, trunc = tree()
    pre = a.path.strip("/")
    files = [x for x, _ in sorted(items) if x == pre or x.startswith(pre + "/")]
    if not files:
        die(f"لا شيء تحت {a.path}", 2)
    out = pathlib.Path(a.o)
    n = 0
    for path in files:
        raw, _ = get_bytes(path)
        rel = pathlib.PurePosixPath(path).name if path == pre else path[len(pre) + 1:]
        dest = out / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(raw or b"")
        if (raw or b"").startswith(b"#!"):
            dest.chmod(0o755)
        n += 1
    print(f"OK نُزّل {n} ملفًا إلى {out}")


def git_blob_sha(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def code_repo_of(project_md):
    m = re.search(r"github\.com[/:]([A-Za-z0-9_.\-]+)/([A-Za-z0-9_.\-]+?)(?:\.git)?(?=[\s)>\]\"'،,؛/]|$)", project_md or "")
    return f"{m.group(1)}/{m.group(2)}" if m else None


def sync_report(project, state_text=None, project_text=None):
    """يقارن آخر commit مسجّل في STATE بمستودع الكود. لا يوقف البرنامج أبدًا."""
    try:
        if project_text is None:
            project_text, _ = get_file(f"projects/{project}/PROJECT.md")
        if state_text is None:
            state_text, _ = get_file(f"projects/{project}/STATE.md")
        repo = code_repo_of(project_text)
        head = "===== تزامن مستودع الكود ====="
        if not repo:
            return head + "\n(لا رابط صالح لمستودع الكود في PROJECT.md؛ لا يمكن فحص التزامن.)"
        m = re.search(r"آخر commit على main عند آخر حفظ:\s*`?([0-9a-fA-F]{7,40})", state_text or "")
        rec = m.group(1).lower() if m else None
        tk = os.environ.get("PROJECT_TOKEN") or TOKEN
        st, js = call("GET", f"/repos/{repo}/commits?per_page=50&t={int(time.time())}", token=tk)
        if st != 200 or not isinstance(js, list):
            return head + f"\n(تعذّر قراءة {repo} [{st}]. تحقق من PROJECT_TOKEN أو من أن المستودع موجود.)"
        def fmt(c):
            a = c.get("commit", {}).get("author", {})
            return f"  {c['sha'][:7]} {a.get('date','')[:16].replace('T',' ')} {a.get('name','')[:14]}: {c['commit']['message'].splitlines()[0][:90]}"
        if not rec:
            return head + f"\n{repo}: لم يُسجَّل «آخر commit على main عند آخر حفظ» في STATE بعد. آخر 10 commits:\n" + "\n".join(fmt(c) for c in js[:10])
        idx = next((i for i, c in enumerate(js) if c["sha"].lower().startswith(rec) or rec.startswith(c["sha"].lower()[:len(rec)])), None)
        if idx is None:
            return head + f"\n{repo}: الـ commit المسجّل ({rec[:7]}) ليس في آخر 50 commit. تغيّر الكثير بعد آخر حفظ، أو أُعيدت كتابة التاريخ. اقرأ git log بنفسك قبل أن تتابع."
        if idx == 0:
            return head + f"\n{repo}: لا commits جديدة بعد آخر حفظ ({rec[:7]}). الذاكرة متزامنة مع الكود."
        return head + f"\n{repo}: دخلت {idx} commit بعد آخر حفظ ({rec[:7]}). اقرأها قبل أن تتابع، فقد تكون عملًا أنجزته دردشة سابقة أو تعديلًا يدويًا:\n" + "\n".join(fmt(c) for c in js[:idx])
    except SystemExit:
        return "===== تزامن مستودع الكود =====\n(تعذّر الفحص: لا اتصال.)"


def cmd_sync(a):
    if not valid_name(a.project):
        die("اسم مشروع غير صالح.")
    print(sync_report(a.project))


MANAGED_PREFIX = ("prompts/", "skills/", "tools/", "projects/_template/")
MANAGED_FILES = {"README.md", "THIRD_PARTY_NOTICES.md", ".gitignore"}


def managed(path):
    return path in MANAGED_FILES or path.startswith(MANAGED_PREFIX)


def tree_full(repo, token, branch):
    st, js = call("GET", f"/repos/{repo}/git/trees/{urllib.parse.quote(branch)}?recursive=1&t={int(time.time())}", token=token)
    if st != 200 or not isinstance(js, dict) or "tree" not in js:
        explain(st, js, f"قراءة شجرة {repo}")
    if js.get("truncated"):
        die(f"شجرة {repo} مقتطعة (كبيرة جدًا).")
    return {t["path"]: t["sha"] for t in js["tree"] if t["type"] == "blob"}


def fetch_src(repo, branch, path, sha, token):
    if not token:  # مصدر عام بلا مفتاح: raw أولًا (لا يستهلك حد API)، ونتحقق بالـ sha
        url = f"https://raw.githubusercontent.com/{repo}/{urllib.parse.quote(branch)}/{quote(path)}"
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "handoff-hf"}), timeout=60) as r:
                data = r.read()
            if git_blob_sha(data) == sha:
                return data
        except Exception:
            pass
    st, js = call("GET", f"/repos/{repo}/git/blobs/{sha}", token=token)
    if st != 200:
        explain(st, js, f"قراءة {path} من {repo}")
    return base64.b64decode(js["content"])


def cmd_upgrade(a):
    src = re.sub(r"(?:https?://github\.com/)?([^/\s]+/[^/\s]+?)(?:\.git)?/?$", r"\1", a.source.strip())
    if src.lower() == REPO.lower():
        die("المصدر والهدف مستودع واحد.")
    stoken = os.environ.get("SRC_TOKEN", "")
    sbranch = a.branch or "main"
    stree = {p: sh for p, sh in tree_full(src, stoken, sbranch).items() if managed(p)}
    if not stree:
        die(f"لم أجد ملفات نظام في {src} (prompts/ أو skills/ أو tools/ ...).")
    ttree = {p: sh for p, sh in tree_full(REPO, TOKEN, BRANCH).items() if managed(p)}
    updates, added, changed = {}, [], []
    for path, sh in sorted(stree.items()):
        data = fetch_src(src, sbranch, path, sh, stoken)
        try:
            txt = data.decode("utf-8")
            if src in txt:
                data = txt.replace(src, REPO).encode("utf-8")
        except UnicodeDecodeError:
            pass
        new_sha = git_blob_sha(data)
        if path not in ttree:
            updates[path] = data
            added.append(path)
        elif ttree[path] != new_sha:
            updates[path] = data
            changed.append(path)
    removed = sorted(p for p in ttree if p not in stree) if a.prune else []
    print(f"المصدر: {src}@{sbranch}  ←  الهدف: {REPO}@{BRANCH}")
    print(f"جديد: {len(added)} | معدّل: {len(changed)} | سيُحذف (--prune): {len(removed)} | بلا تغيير: {len(stree) - len(added) - len(changed)}")
    for p in added:
        print("  + " + p)
    for p in changed:
        print("  ~ " + p)
    for p in removed:
        print("  - " + p)
    print("لا يُمسّ أبدًا: projects/<مشروع>/ و INDEX.md (ذاكرة مشاريعك).")
    if not updates and not removed:
        print("الهدف محدّث بالفعل.")
        return
    if not a.yes:
        print("هذه معاينة فقط. أضف --yes للتنفيذ.")
        return
    sha = commit_changes(removed, updates, f"upgrade system files from {src}")
    print(f"OK رُفع commit {sha[:7]} على {REPO}.")


def main():
    ap = argparse.ArgumentParser(description="handoff: قراءة/كتابة الذاكرة على GitHub")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("read")
    r.add_argument("project", nargs="?")
    r.add_argument("-n", type=int, default=8, help="عدد أسطر LOG الأخيرة")
    r.add_argument("--copy", action="store_true", help="انسخ الناتج للحافظة")
    r.add_argument("--out", help="اكتب الناتج في ملف")
    r.set_defaults(fn=cmd_read)
    w = sub.add_parser("write")
    w.add_argument("path")
    w.add_argument("-m", required=True)
    w.add_argument("--file")
    w.add_argument("--force", action="store_true")
    w.add_argument("--binary", action="store_true", help="ملف ثنائي (صورة، فيديو...) حتى 50MB")
    w.set_defaults(fn=cmd_write)
    g = sub.add_parser("get")
    g.add_argument("path")
    g.add_argument("-o", help="ملف الإخراج")
    g.set_defaults(fn=cmd_get)
    l = sub.add_parser("ls")
    l.add_argument("prefix", nargs="?")
    l.set_defaults(fn=cmd_ls)
    f = sub.add_parser("find")
    f.add_argument("pattern")
    f.add_argument("project", nargs="?")
    f.add_argument("--case", action="store_true", help="تمييز حالة الأحرف")
    f.set_defaults(fn=cmd_find)
    pl = sub.add_parser("pull")
    pl.add_argument("path")
    pl.add_argument("-o", required=True, help="مجلد الإخراج")
    pl.set_defaults(fn=cmd_pull)
    rm = sub.add_parser("rm")
    rm.add_argument("paths", nargs="+")
    rm.add_argument("-m")
    rm.add_argument("--force", action="store_true")
    rm.set_defaults(fn=cmd_rm)
    dr = sub.add_parser("drop")
    dr.add_argument("project")
    dr.add_argument("--purge-history", action="store_true")
    dr.set_defaults(fn=cmd_drop)
    sy = sub.add_parser("sync")
    sy.add_argument("project")
    sy.set_defaults(fn=cmd_sync)
    up = sub.add_parser("upgrade")
    up.add_argument("source", help="الحساب/المستودع (أو رابطه) الذي تُنسخ منه ملفات النظام")
    up.add_argument("--branch")
    up.add_argument("--yes", action="store_true")
    up.add_argument("--prune", action="store_true", help="احذف من الهدف ملفات نظام لم تعد في المصدر")
    up.set_defaults(fn=cmd_upgrade)
    pg = sub.add_parser("purge-history")
    pg.add_argument("--yes", action="store_true")
    pg.set_defaults(fn=cmd_purge)
    p = sub.add_parser("append")
    p.add_argument("path")
    p.add_argument("-m", required=True)
    p.add_argument("--file")
    p.set_defaults(fn=cmd_append)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
