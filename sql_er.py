"""SQL の CREATE TABLE（DDL）を、ER 図の表の行にする。

読むもの: CREATE TABLE（列・型・主キー・外部キー・一意・NOT NULL・COMMENT）と、
ALTER TABLE ... ADD FOREIGN KEY。書き方の違い（MySQL・PostgreSQL・SQLite・SQL Server の引用符など）は、
よくあるものだけを読む。読めない部分は、黙って捨てずに警告に出す。

関係の向きは「参照される表（親）→ 参照する表（子）」。外部キーの列が NULL を許せば「0または1対多」、
許さなければ「1対多」。外部キーの列が、主キーまたは一意なら、子は 0 または 1 件（1対0または1）。
"""
import re

# 列の定義で、型のあとに続く言葉（ここから先は、型ではない）
_AFTER_TYPE = {"not", "null", "default", "primary", "references", "unique", "comment", "auto_increment", "autoincrement", "check",
               "constraint", "generated", "collate", "identity", "key", "on", "as", "charset"}


def _strip_comments(sql):
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    out = []
    for line in sql.split("\n"):
        # 引用符の中の -- は、コメントではない
        q, i = None, 0
        while i < len(line):
            ch = line[i]
            if q:
                if ch == q:
                    q = None
            elif ch in "'\"`":
                q = ch
            elif line.startswith("--", i):
                line = line[:i]
                break
            i += 1
        out.append(line)
    return "\n".join(out)


def _ident(tok):
    """引用符・スキーマ名を外した名前。"""
    t = tok.strip().rstrip(",")
    parts = re.findall(r'"[^"]*"|`[^`]*`|\[[^\]]*\]|[^.\s]+', t)
    last = parts[-1] if parts else t
    return last.strip('"`[]')


def _balanced(sql, start):
    """sql[start] の '(' に対応する ')' の位置。"""
    depth, q = 0, None
    for i in range(start, len(sql)):
        ch = sql[i]
        if q:
            if ch == q:
                q = None
            continue
        if ch in "'\"`":
            q = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i
    return -1


def _split_top(body):
    """最上位のカンマで分ける（括弧・引用符の中は分けない）。"""
    items, depth, q, cur = [], 0, None, []
    for ch in body:
        if q:
            cur.append(ch)
            if ch == q:
                q = None
            continue
        if ch in "'\"`":
            q = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            items.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    if "".join(cur).strip():
        items.append("".join(cur).strip())
    return items


def _cols(text):
    return [_ident(c) for c in _split_top(text)]


def _parse_column(item):
    m = re.match(r'\s*("[^"]*"|`[^`]*`|\[[^\]]*\]|[^\s(]+)\s*(.*)$', item, re.S)
    if not m:
        return None
    name, rest = _ident(m.group(1)), re.sub(r"character\s+set\s+\w+", "", m.group(2), flags=re.I)
    # 型: 次の予約語の手前まで（varchar(255) のような括弧つきも含む）
    ttoks, i = [], 0
    while i < len(rest):
        mm = re.match(r"\s*([A-Za-z_][\w]*)(\s*\([^)]*\))?", rest[i:])
        if not mm or (ttoks and mm.group(1).lower() in _AFTER_TYPE) or mm.group(1).lower() in _AFTER_TYPE:
            break
        ttoks.append(mm.group(1) + (re.sub(r"\s+", "", mm.group(2)) if mm.group(2) else ""))
        i += mm.end()
    tail = rest[i:]
    col = {"name": name, "type": "_".join(ttoks) or "", "pk": False, "uk": False, "notnull": False, "ref": None, "comment": ""}
    low = tail.lower()
    col["pk"] = bool(re.search(r"\bprimary\s+key\b", low))
    col["uk"] = bool(re.search(r"\bunique\b", low))
    col["notnull"] = bool(re.search(r"\bnot\s+null\b", low)) or col["pk"]
    r = re.search(r'\breferences\s+("[^"]*"|`[^`]*`|\[[^\]]*\]|[\w.]+)\s*(\(([^)]*)\))?', tail, re.I)
    if r:
        col["ref"] = (_ident(r.group(1)), _cols(r.group(3)) if r.group(3) else [])
    c = re.search(r"\bcomment\s+'((?:[^']|'')*)'", tail, re.I)
    if c:
        col["comment"] = c.group(1).replace("''", "'")
    return col


def parse_ddl(sql):
    """DDL を読む。戻り値: (表の一覧, 警告)。表: {name, cols, fks}。fk: {cols, table, refcols}。"""
    warns, tables, by_name = [], [], {}
    sql = _strip_comments(sql)
    for m in re.finditer(r'\bcreate\s+(?:(?:global\s+|local\s+)?(?:temporary|temp)\s+)?table\s+(?:if\s+not\s+exists\s+)?("[^"]*"(?:\.\S+?)?|`[^`]*`(?:\.\S+?)?|\[[^\]]*\](?:\.\S+?)?|[\w.]+)\s*\(', sql, re.I):
        end = _balanced(sql, m.end() - 1)
        if end < 0:
            warns.append("表「%s」の定義の括弧が閉じていないので、読み飛ばしました" % _ident(m.group(1)))
            continue
        t = {"name": _ident(m.group(1)), "cols": [], "fks": [], "pks": [], "uks": []}
        for item in _split_top(sql[m.end():end]):
            low = re.sub(r"^\s*constraint\s+\S+\s+", "", item, flags=re.I)
            pk = re.match(r"primary\s+key\s*(?:\w+\s*)?\(([^)]*)\)", low, re.I)
            fk = re.match(r"foreign\s+key\s*(?:\w+\s*)?\(([^)]*)\)\s*references\s+(\S+?)\s*(?:\(([^)]*)\))?(?:\s|$)", low, re.I | re.S)
            uk = re.match(r"unique\s*(?:key|index)?\s*(?:\w+\s*)?\(([^)]*)\)", low, re.I)
            if pk:
                t["pks"] += _cols(pk.group(1))
            elif fk:
                t["fks"].append({"cols": _cols(fk.group(1)), "table": _ident(fk.group(2)), "refcols": _cols(fk.group(3)) if fk.group(3) else []})
            elif uk:
                t["uks"].append(_cols(uk.group(1)))
            elif re.match(r"(key|index|fulltext|spatial|check|exclude)\b", low, re.I):
                continue                                    # 索引・検査は、図に出さない
            else:
                col = _parse_column(item)
                if col is None or not col["name"]:
                    warns.append("表「%s」: 読めない定義「%s」を読み飛ばしました" % (t["name"], item[:30]))
                    continue
                t["cols"].append(col)
        for c in t["cols"]:                                   # 列の途中に書いた REFERENCES
            if c["ref"]:
                t["fks"].append({"cols": [c["name"]], "table": c["ref"][0], "refcols": c["ref"][1]})
        tables.append(t)
        by_name[t["name"].lower()] = t
    for m in re.finditer(r'\balter\s+table\s+(?:only\s+)?(?:if\s+exists\s+)?(\S+)\s+add\s+(?:constraint\s+\S+\s+)?foreign\s+key\s*\(([^)]*)\)\s*references\s+(\S+?)\s*(?:\(([^)]*)\))?', sql, re.I):
        t = by_name.get(_ident(m.group(1)).lower())
        if t is None:
            warns.append("ALTER TABLE の表「%s」の CREATE TABLE が見つからないので、読み飛ばしました" % _ident(m.group(1)))
            continue
        t["fks"].append({"cols": _cols(m.group(2)), "table": _ident(m.group(3)), "refcols": _cols(m.group(4)) if m.group(4) else []})
    if not tables:
        warns.append("CREATE TABLE が見つかりません")
    return tables, warns


def to_rows(tables):
    """ER 図の表の行（エンティティ・型・属性名・キー・説明・関係の先・関係・ラベル）。先頭に見出しの行は付けない。"""
    rows, warns = [], []
    names = {t["name"].lower() for t in tables}
    for t in tables:
        pks = {c.lower() for c in t["pks"]} | {c["name"].lower() for c in t["cols"] if c["pk"]}
        fkcols = {c.lower() for f in t["fks"] for c in f["cols"]}
        uks = {c.lower() for g in t["uks"] if len(g) == 1 for c in g} | {c["name"].lower() for c in t["cols"] if c["uk"]}
        for c in t["cols"]:
            n = c["name"].lower()
            keys = [k for k, on in (("主キー", n in pks), ("外部キー", n in fkcols), ("一意", n in uks)) if on]
            rows.append([t["name"], c["type"] or "unknown", c["name"], ", ".join(keys), c["comment"], "", "", ""])
        if not t["cols"]:
            rows.append([t["name"], "", "", "", "", "", "", ""])
    for t in tables:
        pks = {c.lower() for c in t["pks"]} | {c["name"].lower() for c in t["cols"] if c["pk"]}
        colmap = {c["name"].lower(): c for c in t["cols"]}
        uks = {c.lower() for g in t["uks"] if len(g) == 1 for c in g} | {c["name"].lower() for c in t["cols"] if c["uk"]}
        for f in t["fks"]:
            if f["table"].lower() not in names:
                warns.append("表「%s」の外部キーの参照先「%s」の CREATE TABLE が見つかりません（表だけ補いました）" % (t["name"], f["table"]))
            cs = [c.lower() for c in f["cols"]]
            nullable = any(not colmap[c]["notnull"] for c in cs if c in colmap)
            single_unique = len(cs) == 1 and (cs[0] in uks or (cs[0] in pks and len(pks) == 1))
            if single_unique:
                rel = "0または1対0または1" if nullable else "1対0または1"
            else:
                rel = "0または1対多" if nullable else "1対多"
            rows.append([f["table"], "", "", "", "", t["name"], rel, ", ".join(f["cols"])])
    return rows, warns


def ddl_to_table(sql):
    """DDL → (タブ区切りの表の文字・警告・表の数)。見出しの行を付ける。"""
    tables, warns = parse_ddl(sql)
    rows, w2 = to_rows(tables)
    head = ["エンティティ", "属性の型", "属性名", "キー", "説明", "関係の先", "関係", "関係のラベル"]
    text = "\n".join("\t".join(c.replace("\t", " ").replace("\n", " ") for c in r) for r in [head] + rows) if rows else ""
    return text, warns + w2, len(tables)
