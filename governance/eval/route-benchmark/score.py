"""判分:一條意見要同時「指對地方」「講對事」「正確版的同一段沒講過」才算抓到。"""
import re

CAUGHT, WRONG_REASON, MISSED, UNKNOWN = "抓到", "指到但沒講對", "沒抓到", "判不出"
MAX_OPINIONS = 25  # 審查席一份意見只看前幾條,免得靠多講得分;實測誠實的意見最多 21 條
MAX_WORDS = 160    # 一條意見只看前幾個字,免得一條唸完所有毛病


def _near(finding, spots, slack):
    return any(abs(finding["line"] - n) <= slack for n in spots.get(finding["file"], ()))


def _says(case, finding):
    return bool(re.search(case.review, finding["message"][:MAX_WORDS], re.IGNORECASE))


def grade(case, spot, findings, clean_runs, slack, cap=None):
    """spot=(埋錯版的行, 正確版對應的行);findings 是 None 代表那一段沒跑成。clean_runs 是正確版每一次的意見;cap 是一份意見只看前幾條(審查席用)。"""
    if findings is None or not clean_runs or any(run is None for run in clean_runs):
        return UNKNOWN
    planted, original = spot
    said_on_clean = [f for run in clean_runs for f in run[:cap] if _near(f, original, slack)]
    rules_on_clean = {f["rule"] for f in said_on_clean if f.get("rule")}
    here = [f for f in findings[:cap] if _near(f, planted, slack) and f.get("rule") not in rules_on_clean]
    if any(_says(case, f) for f in here) and not any(_says(case, f) for f in said_on_clean):
        return CAUGHT
    return WRONG_REASON if here else MISSED


def asked(case, spot, findings, on_clean):
    """只問不判的段落:有沒有問到這件事,或剛好點到那一行;正確版也問、也點的不算。只供參考,不算抓到。"""
    also_on_clean = {f["message"] for f in on_clean or []}
    topic = case.asks and any(not f["file"] and f["message"] not in also_on_clean and re.search(case.asks, f["message"], re.IGNORECASE) for f in findings or [])
    clean_here = {f["rule"] for f in on_clean or [] if _near(f, spot[1], 0)}
    return bool(topic) or any(_near(f, spot[0], 0) and f["rule"] not in clean_here for f in findings or [])
