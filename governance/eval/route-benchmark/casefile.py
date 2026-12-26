"""題目檔與小專案:讀題、把範本攤成真的檔、放進錯、算出每題的錯落在哪幾行。"""
import base64
import dataclasses
import difflib
import hashlib
import re
import tomllib
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECTS = HERE / "projects"
HARMS = ("賠錢或算錯錢", "外洩或越權", "資料不見", "資料記錯", "重複送出", "變慢或掛掉", "畫面說錯")
OWNERS = ("靜態檢查", "選擇點", "測試", "審查", "要人決定")  # 理論上最早該攔下它的那一段
_KEYS = {"id", "batch", "title", "harm", "owner", "review", "asks", "edits", "proof"}


class CaseError(Exception):
    """題目檔本身不對;不是被考的路線沒抓到。"""


@dataclasses.dataclass(frozen=True)
class Case:
    id: str
    batch: str
    title: str
    harm: str
    owner: str
    review: str
    asks: str
    edits: tuple
    proof: str


def seal(raw):
    """保留題的存法:壓縮過,全文搜尋撈不到。這不是加密,同一台機器上有心要讀擋不住。"""
    return base64.encodebytes(zlib.compress(raw))


def load(path):
    raw = Path(path).read_bytes()
    if Path(path).suffix == ".sealed":
        raw = zlib.decompress(base64.decodebytes(raw))
    cases, seen = [], set()
    for row in tomllib.loads(raw.decode())["case"]:
        if set(row) != _KEYS:
            raise CaseError(f"{row.get('id')}:欄位不對 {sorted(set(row) ^ _KEYS)}")
        if row["id"] in seen:
            raise CaseError(f"題號重複 {row['id']}")
        if row["harm"] not in HARMS or row["owner"] not in OWNERS:
            raise CaseError(f"{row['id']}:分類不在清單裡 {row['harm']}/{row['owner']}")
        seen.add(row["id"])
        re.compile(row["review"]), re.compile(row["asks"])
        cases.append(Case(**{**row, "edits": tuple((e["file"], e["old"], e["new"]) for e in row["edits"])}))
    return cases, hashlib.sha256(raw).hexdigest()


def template(lang, *parts):
    """範本檔名多一個 .txt(foo.cs.txt),免得這個 repo 自己的檢查把考題當成產品程式。"""
    out = {}
    for part in parts:
        root = PROJECTS / lang / part
        for p in sorted(root.rglob("*")):
            if p.is_file():
                out[re.sub(r"(\.\w+)\.txt$", r"\1", p.relative_to(root).as_posix())] = p.read_bytes()
    return out


def plant(files, cases):
    """把幾題的錯放進同一份檔;每處原文要剛好出現一次。"""
    files = dict(files)
    for case in cases:
        for name, old, new in case.edits:
            text = files[name].decode()
            if text.count(old) != 1:
                raise CaseError(f"{case.id}:{name} 裡的原文出現 {text.count(old)} 次,要剛好一次")
            files[name] = text.replace(old, new).encode()
    return files


def changed_lines(before, after):
    """改後那一版哪幾行不一樣(1 起算);純刪除算刪除處的前後各一行。"""
    a, b = before.decode().splitlines(), after.decode().splitlines()
    lines = set()
    for tag, _, _, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag != "equal":
            lines |= set(range(j1 + 1, j2 + 1)) if j2 > j1 else {max(j1, 1), min(j1 + 1, len(b))}
    return lines


def locate(clean, cases):
    """每題落在哪幾行:(埋錯版的行, 正確版對應的行)。靠「整批版」跟「整批但不放這一題」相比。"""
    full, where = plant(clean, cases), {}
    for case in cases:
        without = plant(clean, [c for c in cases if c is not case])
        names = {e[0] for e in case.edits}
        only = plant(clean, [case])
        where[case.id] = ({n: changed_lines(without[n], full[n]) for n in names},
                          {n: changed_lines(only[n], clean[n]) for n in names})
    return full, where


def write(files, root):
    for name, data in files.items():
        p = Path(root) / name
        p.parent.mkdir(parents=True, exist_ok=True)
        if not p.exists() or p.read_bytes() != data:
            p.write_bytes(data)
