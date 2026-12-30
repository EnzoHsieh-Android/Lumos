severity: major

審查範圍是 580051e80..5038c27a2 的測試包。我在複本裡改壞 8 處,每次跑一支對應測試,8 支全綠。複本已刪除,原目錄沒有改動。

下面的重現指令都是:在複本的 `scripts/lumos` 套上寫明的改法,再跑 `PYTHONDONTWRITEBYTECODE=1 python3.14 scripts/test_lumos.py -k <函式名>`。

## F1 整筆原話只有同意這一半沒有測試守著
severity: major
blocking: 是
依據: repro: 把 `(_so_only_consent(q["text"]) or _so_only_consent(quote))` 改成 `(_so_only_consent(quote))`,跑 `-k t_expsrc_consent_not_basis`
```
===== consent t_expsrc_consent_not_basis rc= 0
33 passed, 0 failed
```
引句:「當引的那一筆整筆只有同意的話、或引出來的那幾個字只有同意時,系統應點名那一列」

- **輸入**:原話是「照建議做」,來源寫 `Q1「建議」`。
- **走到哪**:`scripts/lumos:23298`。`_so_only_consent("照建議做")` 是 True,`_so_only_consent("建議")` 是 False。
- **結果**:現行程式會點名「只是同意」。拿掉前一個運算元後,這一列會標成「引句存在」,S17 的前半條失效,而測試全綠。
- **原因**:S17 的案例引的都是整句,或只含同意的那一段,所以後一個運算元每次都代打。
- **最小修法**:加一條「原話『照建議做』、只引『建議』,應點名只是同意」。

## F2 一格多筆取最弱時,沒查排在哪裡沒有測試
severity: major
blocking: 是
依據: repro: 把 `_ES_WEAKEST` 改成 `("bad", "before", "agreed", "human", "unread")`,跑 `-k t_expsrc_names_bad_rows`
```
===== weakest t_expsrc_names_bad_rows rc= 0
24 passed, 0 failed
直接呼叫 _es_view(Q1「每頁 50 筆」;`a.py`「x = 1」,讀舊程式回查不了):
weak ('unread', ['查不了:算不出'])
weak-mut ('human', ['查不了:算不出'])
```
引句:「[預期結果 S1] 四種寫法各分到對的那一類;一格好幾筆取最弱的。」

- **結果**:改壞後,有一段舊程式沒查到的列會標成「引句存在」,還會被送去逐列看。
- **原因**:`t_expsrc_kinds` 的混寫只有「人+原有」、「人+同意」、「人+不合」。`unread` 只有單筆案例。
- **最小修法**:在 `t_expsrc_kinds` 加「原話+查不了的片段 → 沒查」和「查不了+不合 → 寫法不對」兩條。

## F3 治理帳的原因、沒讀進去幾行、沒回應幾列都沒有斷言
severity: major
blocking: 是
依據: repro: 同時做三處改法(帳上原因一律寫 `"看不懂"`、`"unread"` 寫 0、`"named_open"` 寫 0),跑 `-k t_expsrc_gate_records_only`
```
===== ledger t_expsrc_gate_records_only rc= 0
7 passed, 0 failed
```
引句:「記一筆治理帳:計劃、指紋、各類幾列、寫法不對的(行號與原因)、沒看過幾列、被點名而沒回應幾列、沒讀進去幾行。」

- **位置**:`scripts/lumos:23563`。
- **結果**:S3 唯一的壞列原因剛好是「看不懂」,也就是查不到時的預設值。整個 `_ES_WHYS` 對照壞掉也照綠。帳是「前十份先只記誤擋」的量測依據,記錯原因或記成 0,之後無法回頭分辨。
- **最小修法**:
  - 加一列「引句不在」的壞列,斷言帳上的 `why`。
  - 放一行沒讀進去的列,斷言 `unread == 1`。
  - 放一列被點名未回應的列,斷言 `named_open == 1`,回應後變 0。

## F4 先問順序的後半段沒有測試
severity: major
blocking: 是
依據: repro: 把 `_es_queue` 回傳的尾段 `*decs, *(其他 AI 定), *vals` 改成 `*vals, *(其他 AI 定), *decs`,跑 `-k t_expsrc_ai_rows_listed`
```
===== queue t_expsrc_ai_rows_listed rc= 0
4 passed, 0 failed
```
引句:「沒參與的 AI 列出來的決定(照現有的挑法) → 其他 AI 定的列 → 測試寫死的值。」

- **位置**:`scripts/lumos:23478`。
- **結果**:改壞後,測試寫死的值和決定清單的排位互換,會改變人先被問到的五題。測試只斷言前兩題和總數 5。
- **原因**:`t_expsrc_ai_rows_listed` 沒有決定清單,也沒有測試值。
- **最小修法**:做一個同時有四類來源的案例,斷言整個 `queue` 的順序。

## F5 改不回來的字只測到預期欄
severity: major
blocking: 是
依據: repro: 把 `"\n".join((r["input"], r["body"], r["source"]))` 改成 `r["body"]`,跑 `-k t_expsrc_ai_rows_listed`
```
===== door t_expsrc_ai_rows_listed rc= 0
4 passed, 0 failed
```
引句:「輸入、預期、來源三格字面碰到金流、對外送出、不可逆」

- **位置**:`scripts/lumos:23477`。
- **結果**:「退款」只寫在輸入欄或「沒選」理由裡的 AI 定列,會排到一般 AI 定列,可能掉出先問的五題。
- **最小修法**:S6 案例加兩列,一列只在輸入欄有「退款」,一列只在來源欄有,斷言兩列都排在前面。

## F6 判 partial 不寫另一種做法,收件測試抓不到
severity: major
blocking: 是
依據: repro: 把 `if verdict not in _ER_OK and _real_chars(more) < 4` 改成 `if verdict in ("no", "visible") and _real_chars(more) < 4`,跑 `-k t_expsrc_review_shape`
```
===== partial t_expsrc_review_shape rc= 0
20 passed, 0 failed
```
引句:「`partial` 與 `no` 要在 `other` 寫一種一樣符合那句話、但結果不同的做法」

- **位置**:`scripts/lumos:23725`。
- **結果**:沒有例子的 `partial` 會被收下。印點名時 `other` 是空的,寫計劃的人看不到哪裡只決定了一半。S9 的壞答案清單只有 `no` 和 `visible`。
- **最小修法**:壞答案清單加一條「partial 沒寫另一種做法」。

## F7 四格一樣的兩列併成一筆,完全沒有測試
severity: minor
blocking: 否
依據: repro: 刪掉 `if tuple(c) in rows:` 那段併列,並把字典鍵改成 `(no, *c)`,跑 `-k t_expsrc_review_shape`
```
===== dedupe t_expsrc_review_shape rc= 0
20 passed, 0 failed
```
引句:「四格一模一樣的兩列當成同一筆:編號只有一個」

- **位置**:`scripts/lumos:23342`。
- **結果**:拿掉併列後,同一個編號會出現兩次。下游收件實際會怎樣我沒有重現,所以列 minor。
- **最小修法**:放兩列一樣的列,斷言只有一筆、`lines` 有兩個行號,而且收件交一次就過。〈留給實作〉兩點一樣的情形同樣要補。

## F8 S16 的決定清單與判讀材料沒有對應斷言
severity: minor
blocking: 否
依據: rule:Projects/預期結果寫是誰定的_計劃#S16
引句:「名單上的空計劃,它的決定清單與判讀材料應照舊都在。」

- **現況**:`t_empty_plan_allowed_cases` 最後一段只斷言 `guard["live"]` 和 `guard["tests"]`。它沒有給空計劃收過決定清單,也沒看併題或材料。
- **可能的漏網**:在 `_sd_points` 併題時濾掉零條款的計劃,這支測試碰不到。這一處我沒有實跑,未能重現。
- **最小修法**:先給空計劃收一份決定清單,推送後斷言那一題仍在併題裡。

## F9 手改壞的選項登記,在新計劃這條路沒有案例
severity: minor
blocking: 否
依據: repro: 把 `(q.get("broken_pick") or _sa_is_code(q))` 改成 `_sa_is_code(q)`,跑 `-k t_expsrc_names_bad_rows`
```
===== broken t_expsrc_names_bad_rows rc= 0
24 passed, 0 failed
```
引句:「被取代的、交給 AI 的、只有代號的、舊程式沒有的、散文,各講得出是哪一種。」

- **結果**:`broken_pick` 這個運算元沒有任何 S2 案例走到。改壞後的實際誤判我沒有另外重現。
- **最小修法**:加一筆選項行對不起來、回覆又不像代號的原話,斷言引它會被點名。

## F10 S5 的「條款的值」那一半沒有案例
severity: minor
blocking: 否
依據: rule:Projects/預期結果寫是誰定的_計劃#S5
引句:「系統應讓測試寫死的值與條款的值問或不問都跟沒有來源欄時相同。」

- **現況**:`t_expsrc_never_fewer_questions` 用的 `_EX_CL` 條款沒有任何具體值。列裡的 400 又跟測試的 400 同值,列值被吃掉也看不出來。
- **最小修法**:條款放一個別處沒有的值,列預期再放另一個,分別斷言有來源欄前後都要問。

## 刪掉的舊測試與改掉的期待
- **功能已拿掉,舊行為不需要接手**:舉證表的人說/原有判定、句式用字、`AI 提案` 與 `同意 P1`、舉證表那一路的「人確認過」。
- **有接手**:
  - 讀改動前的程式:S1、S2。
  - 來源欄寫使用者原話算確認過:`test_133` 第 749 行附近。
  - 選中選項的值不再問:`test_139` 的 S4。
  - 改口以後面那筆為準:S2「後來改口」。
- **`test_need_quotes` 改期待**:跟 S12 一致。
- **空過**:我讀到的前置斷言沒有發現空過。`t_empty_plan_allowed_cases` 有「真的挑到選擇點」的前置。

## 固定席筆記
這次機器沒附固定席節點,我照 `/private/tmp/who-decided-lens.txt` 回答。測試包本身不改產品行為,以下只講測試面。

- **lumos-cli-read(搜尋排除 superseded)**:不影響。這包沒碰搜尋的測試。
- **guard-kill(回傳碼順序與 JSON 純度)**:不影響。沒碰相關測試。
- **design-loop(處置閘第五步)**:不影響。沒改處置閘的測試。
- **pitfalls-code-loop**:不影響。沒改分級的測試。
- **測試執行器**:`scripts/test_lumos.py` 只多一行生效日的 `setdefault`,寫法跟其他生效日一致,不改執行器行為。
- **bound-tests-gate**:不影響。刪掉的測試名是否被某條合約綁著,我沒有全圖譜查。
- **測試假綠形態(還原翻紅要配前置斷言)**:F1、F3 屬於同類問題,另一道條件代打或預設值代打,案例沒走到被守的分支。
- **lumos-cli-lifecycle(re-inject 不動 sentinel 外內容)**:不影響。沒碰注入的測試。
- **只列名的其餘節點**:沒有逐篇讀,不作判斷。
- **殘留問答**:`git diff --stat` 查 `governance/residual-index.json` 與 `docs/.governance-log.jsonl`,這次範圍沒有改動,沒有新增殘留要逐條答。

總結:最嚴重等級 major,blocking 共 6 條(F1 到 F6)。
