severity: major

我讀完了整個 engine 包和 `stacks.py` 原檔。`selftest.py` 全部通過;用現在的題目重算兩份基準 json,指紋與總分都一致。問題在量法本身和守衛測試。我沒有跑建置、`run.py` 完整流程,也沒有叫模型。臨時目錄 `/tmp/lumos-seat-work/code-從零專案考題/通才-sonnet` 已刪。

## 發現

### F1 埋錯版的推送範圍跟正確版不同,推送叫停筆數不能互比
severity: major
引句:「pushes["埋錯版的功能"] = route.push(walks[1], "feat/order")」
位置:`governance/eval/route-benchmark/run.py:189`;`route.py` 的 `push`

失敗場景:
- 每個版本各有自己的 `remote.git`。正確版(`walks[-1]`)先推 `main` 再推 `feat/order`。
- 埋錯版(`walks[1]`)的遠端是空的,直接推 `feat/order`。推送掛鉤找不到主線,改從空樹算,連骨架一起掃。
- 基準表的「推埋錯版的功能,叫停 5 筆」混進了骨架的內容。C# 比正確版多一筆,分不出是埋的錯造成的,還是範圍造成的。
- 另外只推了第 a 批(8 題),報告和基準說明都沒寫。

依據: repro: 建一個有 main 與 feat/order 的臨時專案,直接呼叫 `scripts/lumos` 的 `_push_range_start`(舊值全零、ref 為 `refs/heads/feat/order`),分「遠端空」與「遠端已有 main」兩次
```
--- 遠端是空的(埋錯版那個專案)
main= e39e34bf48ab base= 4b825dc642cb 找不到主線(...),新分支首推:從空樹算(截到上線點)
--- 遠端已有 main(正確版那個專案)
main= e39e34bf48ab base= e39e34bf48ab 新分支首推:從跟主線(refs/remotes/origin/main)最近的分岔點 e39e34bf48ab 算
```

### F2 審查席有一次回覆失敗,就會被寫成「帶 lumos 材料少 20 題」
severity: major
引句:「gap = b[len(b) // 2] - a[len(a) // 2]」
位置:`run.py:111`(`verdict`)、`report`、`grade_all`

失敗場景:
- `grade` 只要任一次正確版回覆是 None,整組每一輪、每一題都判「判不出」。
- 所以三次正確版呼叫裡有一次逾時或額度用完,那一組三輪抓到就是 0、0、0。
- `verdict` 只看抓到數、不看判不出,於是下結論「後者少 20 題」。這違反 S2:沒跑成不能算抓到,也不能算乾淨。

依據: repro: 拿 `baseline` 的原始意見,只把「帶 lumos 材料」組正確版第 1 輪設成 None,再跑 `grade_all`、`totals`、`verdict`
```
csharp  一次正確版回覆失敗: [0, 0, 0] 後者少 20 題
kotlin  一次正確版回覆失敗: [0, 0, 0] 後者少 22 題
```

### F3 lumos 審查材料產不出來時沒人知道,「帶材料」組退成裸審加慣例手冊
severity: major
引句:「"--role-cards", "--no-cache", must=False).stdout」
位置:`route.py:160`(`review_material`、`segments_questions`)

失敗場景:
- README 建議用 `--tool <另一份 lumos>` 比做前做後。
- 那一版的 `dispatch-lens` 只要失敗(例如旗標不認得、改版弄壞),回傳碼和空輸出都被忽略。
- `segments_questions` 的 `found or []` 也把提問失敗當成沒有題目。
- 結果照樣標「帶 lumos 材料」,並對「材料有沒有幫助」下結論。一個把派工鏡頭弄壞的改版,量起來只是「分不出」。
- 結果 json 也沒存材料內容,事後查不出來。這次基準的步驟紀錄裡,這幾步沒有非零回傳碼。

依據: repro: 給 `route.review_material` 一個 `lumos` 一律回 rc=2、空輸出的假 Walk
```
'\n\n# 專案的審查材料\n\n\n# 必答的隱患題\n'
```

### F4 `--holdout` 加 `--prove` 會印出保留題逐題題號、不留使用紀錄,還覆寫公開題的證明檔
severity: major
引句:「if a.holdout and not a.seal and (a.out or not (a.who and a.why)):」
位置:`run.py:219` 到 `run.py:240`

失敗場景:
- 有人改了參考版,看到「題目或參考版改過」的錯誤後,順手在保留題指令後面加 `--prove`。
- 每一題的題號和翻紅結果直接印在畫面上,違反 S4「只印總分」。
- `使用紀錄.jsonl` 不會多任何一行。
- `proofs/<語言>.json` 被寫成保留題的指紋和題數。之後公開題一律拒跑,保留題指紋還可能被提交進 repo。
- 做工具的 AI 照這個指令跑,就看到了不該看的題號。

依據: repro: 用公開題加一行註解當假保留題,`run_tests` 換成替身,跑 `run.py --lang csharp --holdout <假目錄> --who x --why y --prove`
```
20:17:53   證明 cs-key-shared:翻紅 1/1
20:17:53   證明 cs-refund-swallow:翻紅 1/1
20:17:53 24 題都證明是真的錯
rc 0
after [... "指紋": "3f3b9529...ea862" ...]   # 原本是 1ac4b585...
使用紀錄存在 False
```

### F5 條款綁的測試守不住 S3、S4:拿掉守衛照樣全綠
severity: major
引句:「if known.get("指紋") != mark:」
位置:`run.py:243`;`selftest.py` 的 `t_stale_proof_is_refused`、`t_holdout_stays_out_of_the_repo`

失敗場景:
- S3 寫「系統應拒絕給分數」。測試只比指紋會不會變、存的指紋對不對,從沒跑到 `main` 裡的拒絕分支。
- 保留題的使用紀錄、`--out` 拒絕、只印總分那條接線也沒有任何測試。
- 兩次檢查不一致就擋下的那一行同樣沒有。
- 任何一個被改壞,CI 都照綠。

依據: repro: 在臨時副本的 `run.py` 逐一改壞,再跑 `selftest.py`
```
拿掉指紋檢查(S3) rc 0 全部通過
拿掉保留題使用紀錄 rc 0 全部通過
保留題改印完整報告 rc 0 全部通過
保留題放行--out rc 0 全部通過
拿掉兩次不一致擋下 rc 0 全部通過
```

### F6 README 說會換掉家目錄、不碰你的設定,審查席那一段其實用真的家目錄
severity: minor
引句:「跑的時候換掉家目錄,不碰你的設定;只共用套件快取。」
位置:`README.md:18`;`reviewer.py:37`

失敗場景:
- `ask` 呼叫模型指令時沒帶 `env`,用的是真的 `HOME`。讀寫使用者的登入狀態與設定目錄,跟文件說的不一樣。
- 同一個函式只接 `TimeoutExpired`。機器上沒裝那支指令時丟 `FileNotFoundError`,`main` 不接,跑完十幾分鐘的機械段後整場當掉,而不是標成「判不出」。
- 使用者層記憶檔會不會因此被讀進審查席,我沒有驗。

依據: file: `governance/eval/route-benchmark/reviewer.py:37`

### F7 「明寫要人的」只比對閘的標題行,幾乎量不到要人幾次
severity: minor
引句:「"human": sum(bool(re.search(」
位置:`route.py:184`

失敗場景:
- 需求要量「要人幾次」。這裡只在彙總的標題行找「要人、簽核」等字。
- 基準裡的標題像 `spec-gate:推送前規格閘擋下(原因見 push-check 列的每一條)`,真正原因(例如要人簽核)在內文。
- 所以報「0 筆」不代表真的不用人。

依據: file: `governance/eval/route-benchmark/baseline/csharp.json:1`(`推送` 段的 `gates` 字串)

### F8 審查席原始回覆跟暫存目錄一起被刪,「判不出」事後查不了
severity: minor
引句:「shutil.rmtree(work, ignore_errors=True)」
位置:`run.py:259`;`reviewer.ask`

失敗場景:
- `ask` 說原始回覆留在 folder,但 folder 在 `work` 底下,跑完就刪。
- 結果 json 只存解析成功的意見;None 的那幾次看不到是額度、換模型還是答非所問。只能整場重跑再花一次模型費。

依據: file: `governance/eval/route-benchmark/run.py:259`

## 證據包逐筆判讀
- **誤報:** Ee4ad6e2317f1, E16b14df287b5, E2f7fe2b4ad40, Eefaf8f8787c1, Ebcbdf57b2ebb, Eef575835a7e3, E6aef04d928a1, E132a1ea6d956, E09236ef621ce, Eaf7739815f9b。理由:都是考題材料裡的 SQL 或程式片段,不是本 repo 的產品熱路徑,N+1 不適用。
- **誤報:** Ecc49b50dd809, E3982d4ee90e5, E56279840b2ad, E1d61e987aca4, E9d95f17d1b16, E8dca88bd031d, Ecd4d91df7609。理由:併發與交易類依派工詞判範圍外,且是考題字串。
- **誤報:** Ef72568f4de29, E71f2cd6c1689。理由:考題材料,不會以本 repo 產品身分執行。
- **誤報:** E0eee74c69657。理由:`run.py:40` 是刻意的負載輪詢,每 10 秒一次。
- **誤報:** E0f56fef80b3c。理由:檔案用 `with` 開,會關。
- **Efd5da2dd1c6e(事件迴圈):** 同意不適用。
- **Ec13ee3166176(平行):** 同意,執行緒池上限 6。
- **E876b46d7022a(外呼):** 只能算部分成立。逾時有處理,但指令不存在、`dispatch-lens` 失敗沒有處理(F3、F6)。表態背書的那支測試沒碰到這兩條。
- **Ef346573f6e5f、Eec3e726527a6(熱路徑、記憶體):** 同意不適用。
- **lint:** 有跑,沒有發現。secret-scan 沒檢查(off)。

## 固定席筆記
- **測試執行器、bound-tests-gate、canary-audit、lumos-cli-read:** 不影響。這次沒改主程式、執行器或搜尋行為,只多一個測試分檔。
- **測試假綠形態(★INVARIANT★):** 沒有違反「還原翻紅釘」這條,因為這不是修 bug。但 F5 是同類的假綠風險。
- **授權與歸屬(★INVARIANT★):** 不影響。沒有改主程式檔頭或複製清單,新的測試分檔帶了 SPDX 兩行。
- **test-quality-handbook、arch-alignment-lens:** 不影響,沒有改它們管的內容。
- **只列名的那幾篇:** 這次沒改它們管的主程式,判不影響;我沒有逐篇打開讀。

最高嚴重度:major(F1 到 F5)
