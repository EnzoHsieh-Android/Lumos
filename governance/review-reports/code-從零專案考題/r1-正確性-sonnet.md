severity: major

我逐段讀了 engine 包,並用小型重現驗了主要發現。我沒有跑建置和完整流程,也沒有讀保留題。`python3.14 -B selftest.py` 全部通過,但下面幾條它都沒有測到。實驗暫存目錄已刪。

### F1 正確版與埋錯版的推送比較,範圍不一樣
severity: major

引句:「pushes["埋錯版的功能"] = route.push(walks[1], "feat/order")」

檔與行:`governance/eval/route-benchmark/run.py:187-189`、`route.py:172-175`(`push`)

具體失敗場景:
- 每個工作目錄有自己的 `remote.git`。
- 「正確版」在 `walks[-1]` 上先推了 `main`,再推 `feat/order`,所以只比功能那一段。
- 「埋錯版」的 `walks[1]` 從沒推過 `main`,第一次就把 `feat/order` 推到空遠端。`lumos push-range` 找不到主線,改從空樹算,骨架也整包算進去。
- 因此 `baseline/README.md` 的「推埋錯版 5 筆、推正確版 4 筆」不是同一把尺。Kotlin 骨架本身就帶「新告警」(見 `kotlin.json` 的「骨架第一次推」),埋錯版這筆分不出是錯造成的還是骨架造成的。

依據: repro: `lumos push-range --diff 000…0..<feat 頂端> --push-remote origin --pushed-ref refs/heads/feat/order`,小型 repo 上分別在沒有與有 `refs/remotes/origin/main` 時跑
```
起點——找不到主線(…),新分支首推:從空樹算(截到上線點)
4b825dc642cb6eb9a060e54bf8d69288fbee4904..8a9c480c…
起點——新分支首推:從跟主線(refs/remotes/origin/main)最近的分岔點 c1c4634eb7ac 算
c1c4634eb7ac…..8a9c480c…
```
有遠端 `main` 的情形是用 `update-ref` 模擬「main 已推過」,我沒有真的推送。

### F2 審查席有一次沒回,結論會寫成「lumos 材料讓它少抓幾題」
severity: major

引句:「gap = b[len(b) // 2] - a[len(a) // 2]」

檔與行:`run.py:108-112`(`verdict`)、`run.py:158`、`score.py` 的 `grade`

具體失敗場景:
- 「帶材料」組的正確版三輪中有一輪逾時或回覆解析失敗,得到 `None`。
- `grade` 對 `any(run is None for run in clean_runs)` 回「判不出」,所以這一組三輪、該批每一題全是判不出,抓到數是 `[0,0,0]`。
- `verdict` 只看抓到數,會印「後者少 N 題」。
- 這就是把沒跑成當成沒抓到,違反驗收條款 S2,也違反 Systems 筆記寫的「不當成沒抓到」。
- 只要有判不出,就應該不下結論。

依據: repro: 8 題,裸審全中;帶材料組的正確版第三輪給 `None`
```
{'裸審': {'每輪抓到': [8, 8, 8], …}, '帶 lumos 材料': {'每輪抓到': [0, 0, 0], '每輪判不出': [8, 8, 8], …}}
後者少 8 題
```

### F3 派工鏡頭失敗時,「帶 lumos 材料」組照樣跑,而且不標示
severity: major

引句:「lens = w.lumos("派工鏡頭", "dispatch-lens", RANGE, "--role-cards", "--no-cache", must=False).stdout」

檔與行:`route.py:158-167`(`review_material`、`segments_questions`)

具體失敗場景:
- `dispatch-lens` 回非零或空輸出(逾時、程式壞掉)。
- `pitfalls` 判不出時,`found or []` 也變成空清單。
- 材料只剩兩個空標題加慣例手冊,照樣當「帶 lumos 材料」跑完,報告寫「分不出」。
- 用 `--tool` 比做前做後時,把鏡頭改壞的那一版看起來只是「沒差」。
- 基準那次鏡頭有沒有內容,我沒有驗。結果檔沒存材料,事後也查不了。

依據: repro: 讓 `lumos` 回 rc=1、stdout 空,呼叫 `route.review_material`
```
'\n\n# 專案的審查材料\n\n\n# 必答的隱患題\n'
```

### F4 測試作弊比對的輸出讀錯欄位
severity: major

引句:「return RAN, [_finding(c.get("file"), c.get("line"), c.get("kind", "guard"), json.dumps(c, ensure_ascii=False)) for c in j["candidates"]]」

檔與行:`route.py:114-118`;真實形狀見 `scripts/lumos` 的 `_tg_cand`

具體失敗場景:
- `test-guard` 的候選用的鍵是 `rule`,沒有 `kind`,所以每一條的規則名都變成 `guard`。正確版同一段只要有任何一種候選,埋錯版的所有候選就全部被扣掉。
- 訊息是整個 JSON,`rule`、`file`、`line`、`key`、`ident` 排在前面。判分只看前 160 字,真正的說明 `message` 被切掉,所以「講對事」比的是檔名和測試名。這會漏認,也可能因檔名含關鍵字而誤認。
- 自測只餵過空的 `candidates`。
- 基準的「測試作弊比對 0 題」因此不能當成工具抓不到的證據。

依據: repro: 照 `_tg_cand` 的形狀餵一條 `tq/skip-added`,印狀態、規則名、說明是否在前 160 字
```
跑了 guard False {"rule": "tq/skip-added", "file": "tests/Shop.Api.Tests/OrderTests.cs", "line": 12, "side": "head", "key": "0123456789abcdef", "ident": "Creates_order_and_charg
```

### F5 `--holdout` 加 `--prove` 會印出保留題號、蓋掉公開題的證明,而且不留紀錄
severity: major

引句:「proof.write_text(json.dumps({"指紋": mark, "日期": today(), "題數": len(cases)}, ensure_ascii=False, indent=1) + "\n")」

檔與行:`run.py:230-241`

具體失敗場景:
- 維護者改了保留題或參考版,照直覺下 `--holdout D --who x --why y --prove`。參數檢查放行。
- `prove` 逐題印題號;失敗時 `CaseError` 也列題號。
- 成功時用保留題的指紋覆寫 `proofs/csharp.json`,之後公開題一律被拒,提交上去自測也會紅。
- `使用紀錄.jsonl` 沒有任何一筆。
- 這違反「保留題只印總分、跑了一定留紀錄」。`--prove` 配 `--holdout`(沒有 `--seal`)應該直接拒絕。

依據: repro: 把評測資料夾複製到臨時目錄,用自製的假保留題,`stacks.prove` 換成替身後跑 `run.main()`
```
證明 HOLD-cs-owner:翻紅 1/1
24 題都證明是真的錯
proofs/csharp.json 指紋 1ac4b585… → 4ff612f6…
使用紀錄.jsonl 存在:False
```

### F6 「只問到」沒有扣掉正確版也問了的相同提問
severity: minor

引句:「topic = case.asks and any(not f["file"] and re.search(case.asks, f["message"], re.IGNORECASE) for f in findings or [])」

檔與行:`score.py:32`

具體失敗場景:棧別提問多半是固定句子,正確版和埋錯版拿到同一句,仍算「只問到」。實跑 `asked(case, spot, [q], [q])` 回 `True`。這個欄位不計分,但基準列了 6/24,讀者容易以為是跟正確版相減過的。自測的「問題講到」只測了正確版沒問的情況。

依據: file: `governance/eval/route-benchmark/README.md:30`

### F7 選擇點指令失敗仍記成「跑了」
severity: minor

引句:「if not rows and "選擇點" not in r.stdout:」

檔與行:`route.py:121-125`

具體失敗場景:`choice-points` 回 rc 3(語法樹掃描算不出來),標題列已經印出「改動選擇點」,讀成「跑了、0 條」。報告也不列這一段的判不出,「只問到」會默默變少。

依據: repro: 餵 rc=3、含標題列與「沒檢查到」的 stdout 給 `route.read_choice`
```
('跑了', [])
```

### F8 審查回覆在 JSON 前面有方括號,整次就判不出
severity: minor

引句:「rows = json.loads(re.search(r"\[.*\]", got["result"], re.DOTALL)[0])」

檔與行:`reviewer.py:49`

具體失敗場景:回覆是 `[注意] 如下 [{…}]`,貪婪比對從第一個 `[` 抓起,解析失敗回 `None`。如果發生在正確版,會連帶觸發 F2。

依據: repro: `reviewer.read` 餵上述字串
```
(None, 0)
```

### F9 等機器閒下來沒有上限
severity: minor

引句:「while os.getloadavg()[0] >= limit:」

檔與行:`run.py:36-41`

具體失敗場景:機器負載長期在 20 以上時,只印一次提示,之後無限等。README 有寫會先等,但沒有上限,也不會放棄。

依據: E0eee74c69657

### 證據包與 manifest 逐筆判定
- **誤報:** E0f56fef80b3c 理由:`run.py` 的 `open("a")` 包在 `with` 裡。
- E0eee74c69657:`sleep` 迴圈是刻意的輪詢,延遲會累積,問題只在沒有上限(F9)。
- **誤報:** Ee4ad6e2317f1, Ecc49b50dd809, E16b14df287b5, E3982d4ee90e5, E2f7fe2b4ad40, Eefaf8f8787c1, Ebcbdf57b2ebb, E56279840b2ad, Eef575835a7e3, E6aef04d928a1, E1d61e987aca4, E132a1ea6d956 理由:都在 `cases/csharp.toml` 的考題字串裡,是題目材料,不是量尺執行的查詢。
- **誤報:** E09236ef621ce, Eaf7739815f9b, Ef72568f4de29, E9d95f17d1b16, E71f2cd6c1689, E8dca88bd031d, Ecd4d91df7609 理由:同上,是 `cases/kotlin.toml` 的考題材料;併發類本來也判範圍外。
- Efd5da2dd1c6e(事件迴圈):不適用,整支是同步腳本。
- E876b46d7022a(外呼):指令與模型呼叫有時限、不重試;例外是 F9 的等待。
- Ef346573f6e5f、Eec3e726527a6:資料量小,無問題。
- Ec13ee3166176:執行緒池固定 6,結果都有 `.result()` 收回。

### 圖譜固定席與角色卡
- **`測試假綠形態`:** 這次不是修 bug,不需要還原翻紅釘。不過 F4 正是「現場走不到被測分支」,自測沒餵過非空候選。
- **`授權與歸屬`:** 不影響。新檔沒有進 `_VENDORED_TOOLKIT`,測試分檔有 SPDX 兩行。
- **`lumos-cli-read`、`bound-tests-gate`、`canary-audit`:** 不影響,這次沒改主程式、推送閘或帳本寫入。
- **其他固定席(`測試執行器`、`test-quality-handbook`、`arch-alignment-lens`,以及只列名的幾篇):** 只新增量尺與一支測試分檔,不改它們描述的行為。只列名的我沒有逐篇開。
- **be-api-compat:** 不適用,沒有改任何對外介面或既有欄位。
- **be-authz:** 不適用,沒有新增端點;保留題的使用限制見 F5。

總結:max severity = **major**(F1–F5)。
