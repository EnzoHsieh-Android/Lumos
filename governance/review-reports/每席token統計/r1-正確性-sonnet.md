severity: major

**F1 上線後的 90 天窗從切點算起,會把切點之後的新輪切掉**
severity: major
blocking: 是——照字面實作,證據包上線滿 90 天之後的新輪既不進「上線前」也不進「上線後」,統計會停在上線第 90 天。
- spec 段落:範圍 3 分段。
- 問題:
  1. 範圍 3 把「上線後」定成「切點後 90 天內」,「上線前」定成「切點前 90 天內」。兩段都是以切點為中心的固定窗,沒有任何一段跟著今天走。
  2. 設切點為 T、今天為 T+120 天,有一輪的 ts 在 T+100 天。它在 T 之後所以不是上線前,又超過 T+90 所以不是上線後,這輪就消失了。
  3. `RETIRE-IF` 要求「證據包上線滿六個月後」判讀這兩個數,但窗口在 T+90 就關了。上線後那格永遠看不到第 91 天之後的帳。
  4. spec 裡沒有任何一句限定「90 天」是從切點算、還是從今天往回算。兩種讀法都會讓某個驗收條款說不通:從今天回算,窗口會和上線前重疊;從切點算,窗口會斷。
- 引句:「「上線後」= 切點後 90 天內、**同一輪(迴圈加輪次)至少有一筆帶 `evidence_path`** 的輪」
- 佐證:
  - `scripts/lumos:20726`:`_loop_ts_key` 只回秒數,沒有任何窗口語意,窗口全要由這份 spec 定。
  - `scripts/lumos:19749`:`cmd_gov` 的 `--since` 預設 90 天、從今天往回算。spec 的 90 天從切點算,兩個 90 天語意不同卻共用同一個詞。

**F2 「沒有載體的輪不算」會讓零折入的乾淨輪從折入數中位數消失,偏掉撤除條件要看的那個數**
severity: major
blocking: 是——證據包若讓更多輪一次就乾淨,這些輪會被從樣本拿掉,「折入數掉三成」的訊號會被掩蓋,甚至反向。
- spec 段落:範圍 5「折入數取那一輪載體的 `folded_set` 條數,載體照 `_review_yield_round` 認……沒有載體的輪不算」。
- 問題:
  1. `_review_yield_round` 認載體的條件是 `next((r for r in rows if r.get("findings_set")), None)`,也就是 `findings_set` 要非空。
  2. 發現數為 0 的乾淨輪不會寫帶非空 `findings_set` 的載體,所以「沒有載體」。
  3. 設上線前有 10 輪,折入數是 3、4、5 各數輪。上線後 10 輪裡有 6 輪乾淨,只剩 4 輪有載體,折入數 2、3、4、4。上線後的中位數會因為零折入的輪被排除而看不出明顯下降,真正的下降訊號就被隱藏。
  4. 同一個程式庫的 `_cap_hint_round` 把「各席 findings 全是 0」明確算成「折入 0、已記帳」。spec 引為先例,卻沒有照抄這個分支。
- 引句:「`folded_set` 不是清單或沒有載體的輪不算」
- 佐證:
  - `scripts/lumos:20372`:`carrier = next((r for r in rows if r.get("findings_set")), None)`,條件是真值判斷。
  - `scripts/lumos:20416-20418`:`elif all(isinstance(r.get("findings"), int) and r["findings"] == 0 for r in rrows): folded, recorded = 0, True`。
  - 實查 `docs/.canary-log.jsonl`:`code-` 開頭迴圈的 `findings_set` 欄位共 1031 筆,全是非空清單,沒有空清單。乾淨輪確實不寫載體,不是假設。

**F3 新段落的擺放位置沒定,S2 照字面會被 `_render_gov_stats` 的早退吃掉,`--node` 也會印錯**
severity: minor
blocking: 否——S2 測試會當場紅,實作者能自己修;但 `--node` 那條不是測試擋得住的行為。
- spec 段落:範圍 2、範圍 5、S2。
- 問題:
  1. `_render_gov_stats` 開頭有 `if not ded and not rows: print("  窗口內無資料"); return`。S2 的情境只有一筆 60 天前的帳、`--since 30`,篩完 `ded` 和 `rows` 都空,函式直接返回。
  2. 新段落不放在這個 return 之前,S2 要驗的「上線前那格仍算到那筆」就永遠印不出來。spec 沒說接進哪個位置。
  3. `gov --stats --node X` 時,函式會印「已縮限到 X 這一篇,以下數字只看它」。canary 列的 `nodes` 是 `[]`,現有 `_raw` 篩掉了它們,但新段落拿的是縮限前另留的整份帳。結果是「只看它」的標頭下面印全庫的 token 中位數。spec 沒說 `--node` 時新段落要略過還是照印。
- 佐證:
  - `scripts/lumos:19372`:`if not ded and not rows:` 後面直接 `return`。
  - `scripts/lumos:20015`:`_raw = [r for r in rows if (not node) or stem(node) in r["nodes"]]`。
  - `scripts/lumos:19368`:`if node:` 印「已縮限到」那行。

**F4 去重與 tokens 型別過濾的先後沒定,先去重可能把有效 tokens 的那一筆丟掉**
severity: minor
blocking: 否——只影響同席同報告兩筆 tokens 不同的少數情形,實查帳上 3 組。
- spec 段落:範圍 4、S4。
- 問題:
  1. 同一席先留痕一筆、再當載體一筆,兩筆 `report_sha256` 相同。
  2. 若先記的那筆 `tokens` 是 `"500"`(字串)或沒有,後記的那筆是 `1000`:先去重、取第一筆,再過濾型別,這席的 token 是 0 筆。先過濾型別、再去重,這席是 1 筆 1000。
  3. spec 兩種順序都講得通,沒有選一種,也沒說「同鍵兩筆 tokens 不同時取哪一筆」。S4 只驗了「兩筆都 1000」。
- 佐證:實查 `docs/.canary-log.jsonl`:`code-` 迴圈同鍵重複 54 組,其中 3 組兩筆 tokens 不同。

**F5 偶數筆的中位數算法與輸出格式沒定**
severity: minor
blocking: 否——奇數筆的驗收條款(S2、S3、S5)不受影響,偶數筆的實作選擇不改變結論方向。
- spec 段落:範圍 5、預期值表 S4。
- 問題:
  1. S4 預期值表寫「席帳樣本 4(1000、400、400、600)」,只驗樣本數,沒寫中位數。四筆排序後是 400、400、600、1000,取平均得 500,取下中位是 400,取上中位是 600。
  2. spec 也沒說整數還是浮點、小數位數。`statistics.median` 會印 `500.0` 或 `500`,視兩筆是否相等而定。
  3. `t_seat_tokens_render` 只有三筆,不會逼實作者選。
- 佐證:`scripts/lumos:22211` 的 `_cost_summary` 只做加總,沒有現成的中位數函式可借用。

**F6 `_roster_kind` 不是 `"design"` 這個條件會把「code」開頭但沒連字號的迴圈收進代碼審**
severity: minor
blocking: 否——實查只有 16 筆帳、沒有 tokens,眼前不會讓數字變錯。
- spec 段落:範圍 3「`_roster_kind(<迴圈>)` 不是 `"design"` 的」。
- 問題:
  1. `_roster_kind` 回三值:`"code"`、`None`、`"design"`。`None` 是「code 開頭但沒有連字號」的歷史帳,函式 docstring 自己說這類帳「indeterminate」。
  2. 「不是 design」會連 `None` 一起收,但範圍 3 的理由是「只算代碼審迴圈」。
  3. 這類迴圈如果是設計審,就會混進上線前的樣本,而依據判讀只在代碼審寫 `evidence_path`。
- 佐證:`scripts/lumos:23875-23882`,`_roster_kind` 的三值。實查帳上有 `codestage`(9 筆)與 `code側刪除傳播守衛`(7 筆),都沒有 tokens。

**逐節結果**
- 範圍 1(讀帳映射):已讀,無 finding。`tokens` 不在 `_GOV_FIELD_TYPES`、`evidence_path` 由依據判讀計劃登記為字串,與 spec 描述一致(`scripts/lumos:19656`)。
- 為什麼 / 白話 / 不做 / 回退 / 依據來源:已讀,無 finding。
- 驗收條款與預期值表:S1、S3、S5 與範圍條文一致;S2、S4 的問題見 F3、F4、F5。
- 實務隱患:spec 提到的風險類為自我治理。「只量審查員控制不了的 token 與折入數」站得住,但 F2 顯示折入數量法本身有偏差,隱患答法漏了這一點。其餘金流、對外送出、不可逆三類標「已排除」,理由是只讀本機帳、不寫帳,成立。資源那條「約兩千筆」與實況不符:`docs/.canary-log.jsonl` 現有 8225 行,量級仍是單次讀檔,不構成失敗場景。
- 固定席節點 `Systems/reversibility-governance-ledger`:本計劃只讀帳、只印、不改任何閘,不影響該節點宣稱的行為與合約。
- 與依據判讀計劃的欄位和生效日一致性:`_REVIEW_BASIS_SINCE` 為帶時區字串、可被 `LUMOS_REVIEW_BASIS_SINCE` 覆寫,與範圍 2 的描述相符。常數與欄位尚未實作,`REVISIT` 已登記。

總結:最嚴重等級 major,blocking 共 2 條
