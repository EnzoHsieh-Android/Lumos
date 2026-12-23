severity: minor

審查範圍是整份 diff(`scripts/lumos`、測試、手冊、派工範本、筆記)。我沒有找到重大問題,下面 3 條都是小問題。

- 跑過的測試:在自己的臨時副本跑 `-k fix_recheck`,結果是 `150 passed, 0 failed`。沒跑其他子集。
- 固定席筆記:派工詞尾端寫鏡頭計算超時,這次沒附節點,也沒有證據包行。
- 這次改到的兩篇 Systems 筆記:`pitfalls-code-loop` 的新段落與程式行為相符。`loop-convergence-recording` 新寫的「兩種都不寫收斂記號」也相符,但帶出 F1 的副作用。

## F1 接受風險放行的迴圈拿不到收斂記號,逃逸統計會漏掉
severity: minor
blocking: 否
引句:「if _fr["verdict"] not in ("recheck", "needs-decision"):   # 還要複看就不算收斂,只是判定照舊通過(末輪修補複看_計劃)」
佐證:file: `scripts/lumos:27859`
依據: repro: 用測試總檔的造帳函式走一遍:三輪、第 3 輪 major 已折 → 凍結 → `loop status --disposal` → `cap-decision --decision accept-risk` → `loop retro --skip` → `code-loop pass`(需先拿掉環境變數 `LUMOS_PANEL_RETIRE_CUTOFF`)
```
since 9999-12-31(舊行為) pass rc 0 marks [('design-loop','converged'), ('loop-retro','cap-decision'), ('loop-retro','skipped'), ('code-loop','fail-open'), ('code-loop','passed')]
since 2026-12-01(新行為) pass rc 0 marks [('loop-retro','cap-decision'), ('loop-retro','skipped'), ('code-loop','fail-open'), ('code-loop','passed')]
```
- **情境**:處置閘那次因為「要複看」沒寫 `converged`。之後人裁接受風險,`code-loop pass` 用的是先前凍結的判定,不需要重跑閘,所以這個記號永遠不會補寫。
- **後果**:`_escape_released_loops` 只認治理帳的 `converged`,這個迴圈就不在「放行了的迴圈」裡。漏掉的正好是沒複看就放行、風險較高的那一群。
- **不受影響的部分**:`code-loop passed` 仍會讓 `loop list` 把迴圈關掉。
- **建議**:`code-loop pass` 走接受風險放行時補寫一筆,或讓逃逸統計也認 `passed` 帶的迴圈編號。

## F2 複看輪還沒記完時,loop next 會叫人去找人裁
severity: minor
blocking: 否
引句:「if disposal and recheck["verdict"] == "recheck":     # 還沒收斂:不寫收斂記號,否則下游統計算成已放行」
佐證:file: `scripts/lumos:31248`
依據: repro: standard 三輪(第 3 輪 major 已折),第 4 輪只記非載體席(minor),再跑 `lumos loop next code-x --spec <材料> --repo <根>`
```
[next] code-x:現在狀態 cap-reached,分級 standard,接下來第 5 輪
  note: 跑滿 3 輪還沒收斂——停下來,剩下的交給人裁決,別無限燒下去
  閘:還沒過(原因:無處置帳),先處理原因再收
  人裁:…先記人裁:lumos loop cap-decision code-x --decision extra-round|accept-risk --note "<理由>"
```
- **情境**:手冊規定 high 要先記資安席、載體最後記,所以複看輪中途一定會經過這個狀態。複看輪的引句錨不到之類的機械問題讓閘沒過時,也會印同一段。
- **問題**:這一輪本來就允許超過上限、不用人裁,工具卻說要交給人。照著做會多記一筆不需要的人裁,接著還要寫跑滿回顧;無人值守的流程會停在這裡。
- **說明**:計劃表格寫「閘沒過照現況」,但「超過上限而且沒有人裁」在這次改動之前記不出新一輪的正常流程,現在變成常態。
- **建議**:結論是「要複看」而且最後一輪已超過上限時,閘沒過就只講「先把閘的原因處理掉」,不印人裁那幾行。

## F3 合併留下的重複列跨輪時,現在會擋下記通過
severity: minor
blocking: 否
引句:「return {"verdict": "undecidable", "why": "order"}」
佐證:file: `scripts/lumos:96026`
依據: repro: 兩輪帳(r1 major、r2 minor)凍結後把整本帳接自己一次(輪次變成 r1、r2、r1、r2),跑 `lumos code-loop pass --loop code-x`
```
生效日設 9999(舊行為):rc 0
生效日設 2026-12-01(新行為):rc 2
擋下:這個迴圈在審查帳裡的輪次順序亂了,判不了最後那次修補要不要再看一次
```
- **情境**:`_codeloop_pass_check_verdict` 的說明寫「逐字重複列不算變(合併留下的),所以比集合」。重複列橫跨兩輪以上時,分輪會判成順序亂了。
- **測試沒抓到**:既有的「逐字重複列不算變:放行」只用單一輪,而且測試總檔把生效日設成 9999。
- **說明**:計劃 S11 有意擋掉順序打亂的帳,訊息也給了走得通的出口。
- **建議**:分輪前先去掉逐字相同的列,或把那句說明改成只限同一輪。

## 八個角度裡沒有找到問題的部分
- **繞過**:超過上限後記新一輪、載體還沒記、判定之後帳又變動、輪次打亂、時間欄壞掉,程式讀起來都擋得住。
- **呼叫端**:`_cap_hint`、`_cap_hint_print`、`_disposal_judge` 新增的參數都有預設值。`_codeloop_pass_accept_risk` 改用共用函式後,行為相同。
- **名冊**:複看輪縮名冊時複製了一份,沒有改到共用表。
- **測試**:S4 的表逐列有案例,也有抓「拿掉記通過那道檢查」的案例。我沒有另外做改壞驗證。

臨時目錄 `/tmp/lumos-seat-work/code-末輪修補複看/通才-sonnet` 已刪。repo 內我沒有改任何檔。

最高嚴重度:minor
