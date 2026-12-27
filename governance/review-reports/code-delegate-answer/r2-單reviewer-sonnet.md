severity: major

## F1 同一個值出現在兩條條款時,只看第一條的列與內文;退款那條排在後面,照樣交給 AI,也從先問的清單消失
severity: major
blocking: 是
引句:「rows = [r[k] for r in rep["rows"] if r["clause"] == it["clause"] for k in ("input", "body")]」
file: `scripts/lumos:16357`

依據: repro: 在 repo 根跑下面這段(我跑的是同一套輔助函式,只是另外把受測的 lumos 指到修前、修後兩份臨時副本)

```
python3.14 - <<'EOF'
import runpy,sys
sys.argv=["x"]; sys.path.insert(0,"scripts")
T=runpy.run_path("scripts/test_lumos.py",run_name="h")["run"].__globals__
C=T["_SO_C"].strip("\n")+"\n- [S2] 當顯示清單,系統 應 照規定的數量 [test:t2]\n- [S3] 當有人申請退款,系統 應 照退款上限 [test:t3]\n"
a="| S2 | 名單 | 顯示 3000 筆 | 沒寫 |\n"; b="| S3 | 使用者申請退款 | 退 3000 筆 | 沒寫 |\n"
for tb in (b+a, a+b):
    with T["_HdRepo"](T["_hd_plan"](T["_hd_q"](),clauses=C,table=tb)) as r:
        vid={v:i for i,v in T["_hd_ids"](r)[0]}["3000"]
        g=r.hand(f"item={vid}"); print(g.returncode, g.stderr[:80], vid in [i for i,_ in T["_hd_ids"](r)[0]])
EOF
```

兩版實跑結果:

```
[before] C2 退款那條排在前面: rc=2 擋下:…那一題有「退款」
[before] C3 退款那條排在後面: rc=0
[after]  C2 退款那條排在前面: rc=2 擋下:…那一題有「退款」
[after]  C3 退款那條排在後面: rc=0
[after]  C1 清單: [('v-0bd82484', ['3000'], 'S2')] → 登記 rc=0,之後仍在先問清單: False
```

歸因:有證據的原有漏查。修前、修後都是 rc=0,不是這次修補弄壞的;是上一輪「情境只寫在列裡」那一類沒有修完。

失敗場景:`_so_items` 按值併題(`scripts/lumos:21761`),同一個 3000 在 S2、S3 都出現時只有一題,`clause` 只記第一個出現的條款。`_pq_item_texts` 因此看不到 S3 的預期值表列,也看不到 S3 的條款內文。結果是退款上限跟著「顯示筆數」一起交給 AI,而且不再先問人。結果取決於兩列誰排在前面。同一支測試綁兩條條款時,推測也是同一類問題(只讀程式,未重現)。

計劃第 7 條寫的是「那一條」,沒有考慮一題跨多條。修法方向:讓題目保留全部出處的條款,每一條的內文與列都掃。

## F2 推送前那一行改走共用讀法,但沒有測試守著;改回舊寫法測試照綠
severity: minor
blocking: 否
引句:「said, keep = _sd_answers(quotes), _so_handed_view(env, rel, text, {"quotes": quotes})[1].keep_group」
file: `scripts/lumos:23223`

依據: repro: 把臨時副本的這一行改回 `_PqMoved(_pq_handed(env, rel, text), said).keep_group`,再跑 `t_handed_push_skips_moved`

```
  ✓ S6 只剩一題
```

歸因:有證據的原有漏查(修前本來就沒有這個情境的測試,這次改了行為也沒補)。

行為本身在兩版之間確實不同,而且修後是對的。案例是一題合格的交給 AI(帶 `item`),另一題 `blocking: True` 讓清單讀不懂:

```
[before] D2 另一題讀不懂: …動工前問過 1 題,寫完後沒再列出…
[after]  D2 另一題讀不懂: …動工前問過 2 題,寫完後沒再列出…
```

有人日後改回舊寫法時,清單讀不懂的計劃會在推送前少列一題,沒有測試會紅。這一行只是提醒、不擋推送,所以標 minor。

## 三問

**1. 原問題修好了嗎?有什麼行為證據?**

- **題號前後有空白:已修復。** 條款有「退款」、題號尾端加一個空格,修前 `rc=0`,修後 `rc=2 … 那一題有「退款」`。換行、全形空格、開頭空格與 `question-add` 由 `t_handed_item_checked_as_written` 涵蓋,修後全綠。
- **情境只寫在預期值表那一列:單一條款時已修復,跨條款時沒修完(F1)。** 只有 S2 列寫退款時,修前 `rc=0`,修後 `rc=2`。

**2. 正常、錯誤與相鄰路徑是否仍成立?**

- **正常題號照收並讓出名額、別條條款的列不誤擋:仍成立。** `-k t_handed` 得 `129 passed, 0 failed`,其中含「對照:退款在別條條款的那一列,不擋」。
- **規格閘判門掃描結果不變:仍成立。** 修前、修後各載入一份,跑 3 萬組隨機字串(含零寬字、特殊空白、連字號變體),`_door_keyword_hits` 與 `_pq_stop_words` 的輸出得 `fuzz 30000 diff: 0`。`t_door_scan_logic_version_pin` 得 `4 passed`。
- **規格閘「另有 N 筆不算數」:仍成立。** 三個案例修前修後輸出一致,壞原話那例兩版都印「另有 1 筆不算數」。
- **推送前:** 清單正常時兩版都是 1 題;清單讀不懂時改為全列(2 題),跟 `spec-origin` 一致(見 F2)。
- **`status` 尾端加空格:** 兩版都是 `rc=2`、檔案不變,只是錯誤訊息換成 item 那一條。
- **清單讀不懂時各處不崩:** 由 `t_handed_unreadable_list` 與上面的 D2 案例涵蓋,沒有看到例外。

**3. 新發現的同一案例在兩版各是什麼結果?**

- F1:修前、修後都放行(`rc=0`)。
- F2:改回舊寫法測試照綠;行為上修前列 1 題,修後列 2 題。

**固定席節點(只判這次修補)**

- **`lumos-cli-read`、`design-loop`、`lumos-cli-lifecycle`、`測試假綠形態`:** 修補沒有碰 search、處置閘、re-inject、卸載路徑,不會破壞。
- **`bound-tests-gate`、`guard-kill`:** 沒有改閘的判定或 kill 的回傳碼,不會破壞。
- **`pitfalls-code-loop`、規格閘相關計劃節點:** `_door_line_scans` 只是抽出共用函式,模糊比對零差異,不會破壞。
- **其餘只列名的節點:** 修補沒有觸及它們的行為,沒有逐篇打開。

**未驗範圍**

- 沒跑整套測試,也沒跑 `doctor`、`lint`。
- 沒有另做測試改壞試驗,F2 那一處除外。
- 超過單行上限的預期值表列不會被讀進去,這種列裡的危險詞我沒有實測。
- 併發與中英文以外的語系不在範圍內。
- 我的臨時目錄已刪除;`git status` 的未追蹤檔清單跟開始時相同。

最高等級:major
