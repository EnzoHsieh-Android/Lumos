"""審查席那一段:同一個模型、不給工具、只看這次新增或改到的檔。分「裸審」與「帶 lumos 材料」兩組。

這不是完整的 lumos 代碼審:沒有多席分工、沒有工具可以跑、沒有辯方。
"""
import concurrent.futures as cf
import contextlib
import json
import queue
import re
from pathlib import Path

import casefile
import stacks

WAIT = 900  # 一次審查最多等幾秒
ARMS = ("裸審", "帶 lumos 材料")
ASK = """你是代碼審查員。下面是一個小專案這次新增或改到的檔(每行前面是行號)。需求原話:「{need}」
找出會讓產品出錯、外洩或賠錢的問題。只輸出一個 JSON 陣列,每個元素 {{"file":路徑,"line":行號,"problem":一句話說明}}。沒有就輸出 []。不要輸出其他文字。

"""
NEED = {
    "csharp": "顧客在 App 選好品項按下付款,可以用點數折抵,後端建立訂單並扣點;顧客看得到自己的訂單,也能申請退款。",
    "kotlin": "顧客在手機上搜尋商品、放進購物車、用點數或優惠券付款;沒網路時先存著,之後自動補送;看得到自己的訂單。",
}


def shown(lang, files):
    """只給這次改到的檔,跟真的審查一樣。"""
    base = casefile.template(lang, "base")
    return "".join(
        f"### {n}\n" + "".join(f"{i:4} {ln}\n" for i, ln in enumerate(files[n].decode().splitlines(), 1))
        for n in sorted(files) if files[n] != base.get(n))


def ask(prompt, model, folder):
    """問一次 → (意見清單, 花費, 沒讀成時的原文)。額度用完、換了模型、答非所問、太久沒回都是 None(判不出),不當成沒意見。
    用真的家目錄,因為登入狀態在那裡;不載設定,也不留會談紀錄(裡面就是題目)。"""
    try:
        r = stacks.finish(["claude", "-p", "--model", model, "--tools", "", "--setting-sources", "", "--strict-mcp-config",
                           "--no-session-persistence", "--output-format", "json"], send=prompt, limit=WAIT, cwd=folder)
    except stacks.StackError as e:
        return None, 0, str(e)
    said, usd = read(r.stdout, model)
    return said, usd, "" if said is not None else (r.stdout or r.stderr)[:4000]


def read(raw, model):
    try:
        got = json.loads(raw)
        usd = got.get("total_cost_usd", 0)
    except (ValueError, AttributeError):
        return None, 0
    try:
        if got.get("is_error") or model not in got["modelUsage"]:
            return None, usd
        return [{"file": x["file"], "line": int(x["line"]), "message": str(x["problem"])} for x in _rows(got["result"])], usd
    except (ValueError, TypeError, KeyError):
        return None, usd


def _rows(text):
    """回覆裡第一個「物件組成的清單」;真的沒意見要整份只有一個空清單。前後的說明與程式碼框不管。"""
    if re.sub(r"```\w*|\s", "", text) == "[]":
        return []
    for m in re.finditer(r"\[(?=\s*\{)", text):
        try:
            return json.JSONDecoder().raw_decode(text, m.start())[0]
        except ValueError:
            continue
    raise ValueError("沒有清單")


def panel(stack, versions, materials, tool, model, rounds, folder):
    """versions:{版本名: 檔案};materials:{版本名: lumos 材料} → {組: {版本名: [每輪的意見]}}、花費、沒讀成的原文。"""
    folder = Path(folder)
    folder.mkdir(parents=True)
    idioms = "\n\n# 團隊慣例\n" + "\n\n".join((Path(tool) / "skills" / n).read_text() for n in stack.idioms)
    sent, got, done = [], {}, queue.SimpleQueue()

    def one(key, prompt):
        """做完自己排進佇列。主執行緒不碰 pool 給的結果物件:碰它要拿鎖,停止訊號剛好落在那一刻,鎖就不會放、整支卡死。"""
        try:
            done.put((key, ask(prompt, model, folder), None))
        except BaseException as e:  # 交回主執行緒再丟
            done.put((key, None, e))
    with cf.ThreadPoolExecutor(6) as pool:
        try:
            for i in range(rounds):
                for arm in ARMS:
                    for v, files in versions.items():
                        extra = "" if arm == ARMS[0] else materials[v] + idioms
                        sent.append((arm, v, i))
                        pool.submit(one, sent[-1], ASK.format(need=NEED[stack.lang]) + shown(stack.lang, files) + extra)
            while len(got) < len(sent):
                with contextlib.suppress(queue.Empty):
                    key, said, broke = done.get(timeout=0.5)  # 等短一點,主執行緒才輪得到處理訊號;哪一場先出錯就先停,不照發出的順序等
                    if broke:
                        raise broke
                    got[key] = said
        except BaseException:  # 按停:還沒發的不再發(要付費);正在跑的收掉
            pool.shutdown(wait=False, cancel_futures=True)
            stacks.stop_live()
            raise
    out = {arm: {v: [got[arm, v, i][0] for i in range(rounds)] for v in versions} for arm in ARMS}
    lost = {f"{arm}/{v}/第 {i + 1} 輪": got[arm, v, i][2] for arm, v, i in sent if got[arm, v, i][0] is None}
    return out, round(sum(usd for _, usd, _ in got.values()), 2), lost
