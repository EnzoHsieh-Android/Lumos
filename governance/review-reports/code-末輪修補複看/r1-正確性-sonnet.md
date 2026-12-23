severity: minor

審查對象是 `/Users/enzo/harness/lumos-toolchain-src-section`,下面的路徑都相對這個根目錄。

我沒找到會讓沒看過的修補被記成通過、或超過上限後繞過人裁的路徑。決定函式的各列、記通過、loop next、記帳與處置閘四個呼叫端走下來,主要結論都跟計劃的表一致。`-k t_fix_recheck` 子集在原樹跑出 150 passed, 0 failed。以下四條都是邊角問題。

## F1 治理帳讀不到、剛好到上限時,仍叫人記接受風險
severity: minor
blocking: 否
引句:「if fr["rounds"] >= fr["cap"]:      # 人裁到上限才記得了」
file: `scripts/lumos:96019`

- **輸入**:standard 迴圈跑了 3 輪,第 3 輪 major、折入 1 條,判定檔結果為過;`docs/.governance-log.jsonl` 換成符號連結。
- **走法**:決定函式在輪數沒超過上限時忽略治理帳的讀取錯誤,回「要複看」。`fr` 裡沒帶這個錯誤,所以擋下訊息照樣列出 `cap-decision … accept-risk`。照做會被拒。
- **跟計劃不合**:〈做法〉寫「這時不叫人記人裁,記人裁的指令遇到壞帳一樣會拒絕」。
- **筆記也不精確**:`Systems/pitfalls-code-loop` 寫「治理帳讀不到」屬於判不了就擋,實際只有超過上限才是。
- **影響**:另外兩個出口(開複看輪、skip)仍走得通,所以不是死路。

依據: repro: 暫存 repo 造上述帳本後,依序跑 `lumos code-loop pass --loop code-x` 與 `lumos loop cap-decision code-x --decision accept-risk --note "<理由>"`
```
A pass rc 2
    再開一輪,只看那次修補:lumos loop next code-x --spec …
    人決定不看、接受風險:lumos loop cap-decision code-x --decision accept-risk --note "<理由>"
A decide rc 2 擋下:治理帳 docs/.governance-log.jsonl 讀寫都不碰:docs/.governance-log.jsonl 是符號連結——…;沒有寫帳
```

## F2 走接受風險放行的迴圈,永遠沒有收斂記號
severity: minor
blocking: 否
引句:「if _fr["verdict"] not in ("recheck", "needs-decision"):   # 還要複看就不算收斂」
file: `scripts/lumos:27871`

- **走法**:第 3 輪待複看時問處置閘,閘通過但不寫收斂記號。接著記 `accept-risk`,跑 `code-loop pass` 放行。記通過不會補寫記號。
- **重問閘也補不回來**:跑滿回顧那一步會因為還沒寫回顧而判不過。要先寫回顧或記跳過、再手動問一次閘才有記號,而 pass 不要求這些。
- **後果**:`_escape_released_loops` 只認收斂記號,這個迴圈不會進逃逸率分母,之後它漏網的問題會被算成「未放行迴圈的逃逸」。
- **跟舊行為比**:改動前第 3 輪問閘當下就會寫記號。被漏掉的正好是沒人看過修補、風險較高的那一組。

依據: repro: 三輪待複看帳本上依序跑處置閘、`cap-decision --decision accept-risk`、`code-loop pass`,再查 `_escape_released_loops`,最後重問閘
```
gate rc 0 marks 0
decide 0 pass 0 marks 0
released: set()
gate rerun rc 1 marks 0 ['[disposal] 跑滿回顧: ✗ — 人裁記了 accept-risk,這筆人裁之後沒有已記的回顧或跳過…', '⛔ DISPOSAL GATE FAIL (code-x 輪 r3: 跑滿回顧)']
```

## F3 人裁再開一輪後,開頭行的上限說明對不上
severity: minor
blocking: 否
引句:「("(複看輪可以超過這個數一輪)" if dispatching and n_next > cap else ""))」
file: `scripts/lumos:31106`

- **輸入**:4 輪都是 major,記了 `extra-round` 並跳過回顧,再帶 `--spec` 跑 `loop next`。
- **結果**:印出第 5 輪、最多 3 輪,又說只能超過一輪,實際超過了兩輪。第二輪超額是人裁給的,附註沒有講。

依據: repro: 上述帳本跑 `lumos loop next code-x --spec <材料> --repo <根>`
```
[next] code-x:現在狀態 plant-canary,分級 standard,接下來第 5 輪,這輪要 1 人審,最多跑 3 輪(複看輪可以超過這個數一輪)
```

## F4 複看輪「怎麼派」那段文字沒有測試守著
severity: minor
blocking: 否
引句:「rounds)[1:], dispatching=dispatching)」
file: `scripts/test_lumos.py:231372`

- **改壞方式**:拿掉 `dispatching=dispatching` 這個引數。
- **改壞後的行為**:`loop next` 已經在派複看輪,卻印「再派一輪複看」並叫人再跑一次 `loop next`。「只派上面列的席」和「派工詞另加複看輪專用段」兩句也消失。
- **為什麼沒抓到**:S5 只查「只看那次修補」,而錯的那組文字也含這五個字。
- **嚴重度考量**:這是計劃範圍第 3 點的「講這一輪怎麼派」,但驗收條款沒點名這段措辭,名冊與階段另有測試守著,所以列低。

依據: repro: 複製 `scripts/` 到暫存目錄,拿掉該引數後跑 `python3.14 -B <暫存>/scripts/test_lumos.py -k t_fix_recheck`
```
130 passed, 0 failed, 1 skipped(來源 repo 專用)
```

## 其他必答項

- **固定席筆記**:派工尾端註明鏡頭計算超時、沒附固定席節點,因此沒有逐條合約要答,也沒有殘留段與證據包。我只看了 diff 改到的兩篇 Systems 筆記,除 F1 那句外沒看到跟程式衝突的地方。
- **角色鏡頭卡**:尾端沒附前端卡或後端卡,略過。
- **新增告警與檢核題**:照派工詞視為零,沒有重查。
- **沒跑的部分**:只跑了 `-k t_fix_recheck` 子集,既有的跑滿提示、記通過、處置閘測試沒有另跑。
- **清理**:實驗都在 `/tmp/lumos-seat-work/code-末輪修補複看/正確性-sonnet`,做完已刪除。開工時 repo 就有 `docs/.governance-log.jsonl` 的未提交改動與卷證目錄,我沒有改 repo 的檔案。

最高嚴重度:minor(4 條,都不擋)。
