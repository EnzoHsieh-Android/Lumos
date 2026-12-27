#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# MIT licensed. Full text: scripts/lumos header, or LICENSE at
# https://github.com/EnzoHsieh-Android/Lumos
"""秘密掃描的把關:窄規則(不把 lumos 自己的事件編號當金鑰)、探針(證明工具這次真的有在抓)、認壓縮檔。

這支在敏感路徑清單裡:改它就判高風險。放寬放行面、拿掉探針都得動到這裡(Projects/Lumos自己打開秘密掃描_計劃)。
不匯入主程式,也不自己開程序、不叫 git;主程式核對內容指紋後才載入。"""
import os

# 放行的編號前綴。要跟主程式產生編號的那張表(_EVENT_ID_PREFIXES)完全相同,有測試比對;加一個前綴就是把掃描調鬆
ID_PREFIXES = ("CANARY", "SPEC", "ESC", "EXP", "FR", "DACK", "FCHK", "CHOICE")
NAME_MAX = 5000         # 一次最多問幾個檔名會不會被工具略過(2026-12-26 實測 5,000 個 0.8 秒)
PROBE_DIR = "probe"
PROBE_RULE = "github-pat"
ID_RULE = "generic-api-key"
# 探針的假金鑰。固定值、拆開寫:隨機的值工具會漏抓約三成,會把正常推送說成工具壞了;合在一起寫這支檔自己就會被掃到。
# 每個值都用真的 gitleaks 8.30.1 驗過(t_secret_scan_probe_values_real_tool)
_FAKE = ("gh", "p_", "R7kQ2mZx9LbT4vNc8WdY", "6sHj3PfG5aUe1KqB")
_NEAR = ("62a2e973a", "55043ac92", "d2c794e63", "0ce4f8c1a", "8908d02ce")      # 前綴對、多一個字:一定要照報
_OWN = "53d9c263"                                                              # 正常編號:沒有窄規則時會報,有就不報
_MAGIC = ((0, b"\x1f\x8b"), (0, b"PK\x03\x04"), (0, b"PK\x05\x06"), (0, b"\xfd7zXZ\x00"), (257, b"ustar"))
HEAD_LEN = 262          # 認得出上面每一種要讀的開頭長度


class ProbeFailed(Exception):
    """探針證明不了工具有在抓。old_tool=工具認不得窄規則(太舊)。"""

    def __init__(self, why, old_tool=False):
        super().__init__(why)
        self.old_tool = old_tool


def rules_text():
    """交給工具的規則檔:沿用內建規則,只替通用金鑰那一條疊加一個放行條件。比的是工具「整段比對到的字」,不是整行、不看路徑。"""
    ids = "|".join(ID_PREFIXES)
    return ('title = "lumos"\n[extend]\nuseDefault = true\n[[rules]]\nid = "' + ID_RULE + '"\n[[rules.allowlists]]\n'
            'description = "lumos event ids"\ncondition = "AND"\nregexTarget = "match"\n'
            "regexes = ['''^token\"[ \\t]*:[ \\t]*\"(?:" + ids + ")-[0-9a-f]{8}\"$''']\n")


def is_archive(head):
    """開頭是不是 gz、zip、xz 或 tar(不看副檔名)。"""
    return any(head[at:at + len(m)] == m for at, m in _MAGIC)


def _id_line(tail):
    return '{"kind": "probe", "token": "CANARY-' + tail + '"}\n'


def write_probes(base, names, late):
    """把探針寫進 base/probe/ 底下 → ({base 底下的相對路徑: 種類}, 沒問到會不會被略過的檔名數)。種類是 (control|near|own|name, 專案內的檔名或空字串)。
    names:這次要掃的每個檔名;late():時間到了嗎。寫不進去的檔名(太長)算沒問到;control、near、own 寫不進去照丟 OSError。"""
    fake = "".join(_FAKE) + "\n"
    out = {}

    def put(rel, body, kind, name=""):
        full = os.path.join(base, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as fh:
            fh.write(body)
        out[rel] = (kind, name)          # 分兩格:專案裡真的可能有一支檔就叫 control

    put(f"{PROBE_DIR}/control/a.txt", fake, "control")
    put(f"{PROBE_DIR}/own/a.txt", _id_line(_OWN), "own")
    for i, tail in enumerate(_NEAR):
        put(f"{PROBE_DIR}/near/{i}.txt", _id_line(tail), "near")
    missed = max(0, len(names) - NAME_MAX)
    for i, name in enumerate(names[:NAME_MAX]):
        if late():
            raise TimeoutError
        try:
            put(f"{PROBE_DIR}/n/{i}/{name}", fake, "name", name)       # 各自一層:只差大小寫的檔名不會互蓋
        except OSError:
            missed += 1
    return out, missed


def judge_probes(probes, hits):
    """hits:工具在探針檔上報的 [(相對路徑, 規則)] → 工具會照檔名略過的檔名(排好)。對照或貼邊沒抓到、正常編號被報出來 → ProbeFailed。"""
    seen = {}
    for rel, rule in hits:
        seen.setdefault(probes[rel], set()).add(rule)
    if PROBE_RULE not in seen.get(("control", ""), ()):
        raise ProbeFailed("交給工具的假金鑰它沒有報出來")
    if ID_RULE not in seen.get(("near", ""), ()):
        raise ProbeFailed("長得像編號、但多一個字的假金鑰它沒有報出來(工具壞了,或放行規則寫太寬)")
    if ID_RULE in seen.get(("own", ""), ()):
        raise ProbeFailed("它把正常的 lumos 編號報成金鑰,認不得這道閘的放行規則", old_tool=True)
    return sorted(k[1] for k in probes.values() if k[0] == "name" and PROBE_RULE not in seen.get(k, ()))
