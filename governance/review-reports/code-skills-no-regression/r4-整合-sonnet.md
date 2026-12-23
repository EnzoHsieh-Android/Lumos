severity: major

席名:整合-sonnet(第 4 輪,範圍 d5410f43f..a1b79f9ca)。

我沒找到會讓目前版本把結論寫錯、分數判錯、隔離破掉或程序收不掉的現行行為錯誤。最重的一條是第三輪修補新增的守衛沒有反例。另有三條較輕的,其中一條是修補帶出的排程問題。

## 發現

### F1 「作廢且判分失敗的場次仍要補跑」這道守衛拿掉,自測照綠
severity: major
blocking: 是
依據: repro: 在 repo 複本的評測資料夾,把 `run.py` 的 `one()` 裡 `and not json.loads(out.read_text())["invalid"]` 刪掉,跑 `python3.14 -B selftest.py`。再用 `selftest.bench`:第一次讓 launch 回「逾時」且 `run.grade` 丟例外,第二次恢復正常,對同一個 job 各呼叫一次 `run.one`。
```
改壞後 selftest:0 個沒過
原版  :模型呼叫次數 2 第二次回傳 invalid= []
改壞後:T01__after__claude-sonnet-5-6__1 ['觸發判對'] ['逾時']
        模型呼叫次數 1 第二次回傳 invalid= None
```
引句:「if out.exists() and json.loads(out.read_text()).get("grade_error") and not json.loads(out.read_text())["invalid"]:」
位置:`governance/eval/skills-no-regression/run.py:299`。
- **失敗場景**:有一場逾時或撞額度而作廢,同時判分也丟例外(例如判分指令逾時)。少了後半個條件,重跑只會重判,永遠不改名、不補跑。
- **違反什麼**:登記檔寫「作廢後同題同版補跑」。結果是那一格一直缺場。
- **現況**:目前程式行為是對的,缺的是反例。現有的 `t_void_run_is_retried_and_kept` 判分都成功,走不到這個組合。
- **歸因**:有證據的修復回歸(這個分支是這次修補新增的,修前版沒有;缺的是測試,不是現行行為)。

### F2 觸發題有一場作廢時,規則題的硬規則加跑整批排不出來
severity: minor
blocking: 否
依據: repro: 用 `selftest.full()` 的規則題,把甲題改後版改成 3 場全漏;觸發題 11 句兩版各 5 次(報告建議的排法);比較「全部有效」與「T07 改後第 5 次作廢」。修前版取 `git show c439362a8:governance/eval/skills-no-regression/score.py`。
```
修後,全部有效   :場次 甲:before:4,甲:after:4,甲:before:5,甲:after:5
修後,T07 作廢一場:場次 '' ,超過加跑上限、排不進去的題 ['甲']
修前,T07 作廢一場:場次 甲:before:4,甲:after:4,甲:before:5,甲:after:5
```
引句:「plan = max(REPS, min((len(v) for t in ids & set(reps) for v in reps[t].values()), default=0))」
位置:`governance/eval/skills-no-regression/score.py:170`。
- **原因**:有一格只剩 4 場時,`plan` 變成 4。其他 21 個「句×版」的第 5 次全被算成加跑,超過上限 16,一場都排不出來。
- **影響**:畫面寫「超過加跑上限」,但實際沒用掉任何加跑額度。
- **為什麼只列 minor**:結論仍是「無定論」,不會誤判通過。重跑同一道指令把作廢場補齊後,排程就恢復。
- **歸因**:有證據的修復回歸(修前版不把觸發題算進加跑)。

### F3 修補另外三處改壞後,自測也照綠
severity: minor
blocking: 否
依據: repro: 逐一改壞後各跑一次 `python3.14 -B selftest.py`
```
all([regrade_one(...)]) 改成 all(regrade_one(...))         -> 0 個沒過
拿掉 and "跑的途中手冊被改" not in res["invalid"]           -> 0 個沒過
score.py plan = max(REPS, min(...)) 改成 max(REPS, max(...)) -> 0 個沒過
```
引句:「return 0 if all([regrade_one(a, p) for p in todo]) else 1」
位置:`governance/eval/skills-no-regression/run.py:384`、`run.py` 的 `regrade_one`、`score.py:170`。
- **最值得補的是第一個**:看起來像順手整理的改寫,會讓重判在第一個材料不齊的場次就停下。後面的場次默默保留舊分數。
- **補法**:放兩場,第一場材料不齊,斷言第二場仍被重判。
- **歸因**:有證據的修復回歸(三處都是這次修補新增的寫法,缺反例)。

### F4 判分沒判完、材料又不齊的場次,重跑同一道指令救不回來
severity: minor
blocking: 否
依據: file: `governance/eval/skills-no-regression/run.py:299`
引句:「regrade_one(a, out)                               # 上次跑完了、判分沒判完:補判分就好,不必再花一次額度」
- **失敗場景**:判分沒判完後隔了幾天,`/private/tmp` 的手冊檔被系統清掉。`regrade_one` 回 False,`one()` 照樣回 None,不會補跑。
- **結果**:那一場一直是「判分失敗」,總判定停在無定論。訊息只說「沒有重判」,沒教要刪掉哪個 JSON 才能補跑。
- **驗法**:只讀程式,沒有實跑。
- **歸因**:有證據的原有漏查(修前版的 `still_needed` 對這種紀錄同樣回「已有有效結果,跳過」)。

## 證據包逐條
誤報: E72a2fe1ee26f 理由:`fixtures.py:94` 的 `open` 在題目用的壞程式字串裡,不是執行中的程式,本身也用了 `with`。
誤報: E91f3b7940b61, Ea5c9fdd1beef 理由:兩個 `threading.Event` 只做 set 與 is_set,沒有需要鎖的複合操作。
誤報: Ec8f3d5c534a8, Ed3cc93dd5792 理由:`raw.open` 與 `tarfile.open` 都在 `with` 裡。
誤報: E92a0999af4e2, Ef0513359c25d, Eb139c2f05ed3 理由:是測試裡有期限的輪詢等待。
誤報: Efd5da2dd1c6e 理由:沒有 asyncio 事件迴圈。

- **E876b46d7022a(外呼)、Ec13ee3166176(平行)**:同意已滿足。外呼都有逾時,中斷的兩段式收尾自測通過。
- **Ef346573f6e5f、Eec3e726527a6(熱路徑、記憶體)**:同意不適用。

## 圖譜固定席
- **`Systems/測試假綠形態`、`test-quality-handbook`、`測試執行器`、`arch-alignment-lens`、`bound-tests-gate`、`canary-audit`、`guard-kill`**:不影響。牽連只因 `scripts/test_lumos.py` 新增一支呼叫自測的測試,沒改執行器或任何閘的行為。
- **`Systems/授權與歸屬`**:不影響。沒動授權檔、`_VENDORED_TOOLKIT` 或主程式檔頭,評測資料夾不在複製清單的改動裡。
- **其餘只列名的節點**:不影響。`scripts/` 底下只改了上述測試總檔的 10 行。
- **殘留問答**:沒有。`governance/residual-index.json` 在這個範圍沒有改動,治理帳新增的行裡沒有 `residual-ask`。
- **`Systems/技能檔改版評測`**:「守衛清單每一項各給一個案例」這條,沙盒的擋讀清單確實逐項有案例。F1、F3 是清單之外的分支缺反例。

## 照〈下次怎麼重跑〉演練
在臨時 repo 用登記的兩個提交呼叫 `setup_arms.build`(沒走 `main`,因為它固定寫 `/private/tmp`)。
- **匯出與指紋**:`--pin` 成功,三版手冊指紋與 `results/pins.json` 一致。工具指紋不同,原因是 `bin/lumos` 寫了絕對路徑,屬預期。
- **起點與排次**:11 題加 T01 的起點都建得起來;`--need 30/33` 印出每版 55 場。
- **數字核對**:28 條有效檢查、16 條硬規則、152 場、改前 89.1%、改後 94.5%,與 `results/` 和 `effective.json` 對得上。
- **沒走到的**:實際跑題、試跑產生有效清單、Opus 小組。沒看到登記檔、報告、兩篇筆記之間有會導致錯誤操作的矛盾。

## 三問

**① 原問題的修復有什麼行為證據?**
- 我在 HEAD 跑 `selftest.py`,結果 0 個沒過。
- 修前紅燈我只看到作者留的 `r3-repro.txt`(10 支沒過),沒有自己重跑。
- 自己做過修前修後對照的只有 F2 的排程。其中「觸發題排 30 次不再誤排加跑」由 `t_trigger_reruns_count_what_already_ran` 在修後通過。

**② 正常、錯誤與相鄰路徑是否成立?**
- **自測涵蓋且通過**:型號不對重判後仍作廢、判分被打斷後補判分、nohup 掛斷照跑、重判被終止時收掉判分指令、含空白路徑、匯出。
- **有問題的**:相鄰路徑見 F2、F4。
- **未判定**:
  - 拿掉 `session-env` 與 `shell-snapshots` 的寫入放行後,真的 `claude` 的 Bash 工具是否仍正常。我不能呼叫模型,只有作者的煙霧測試宣稱。
  - 「218 場重判成績不變」需要原始材料,我沒有驗。
- **沒涵蓋的案例**:又跑改欄位指令又用 sed 改開頭、請沙盒外程式代勞、套件快取被改。三者都是已載明的已知限制。

**③ 新發現在修前、修後各是什麼結果?**

| 發現 | 修前 | 修後 |
|---|---|---|
| F1 | 沒有這個分支 | 行為正確,缺反例 |
| F2 | 照常排出甲題 4 場 | 排不出任何場次(實跑兩版) |
| F3 | 沒有這三處寫法 | 改壞照綠 |
| F4 | 跳過不補跑(讀碼) | 重判失敗後同樣不補跑(讀碼) |

臨時目錄 `/tmp/lumos-seat-work/code-skills-no-regression/整合-sonnet` 已刪除。repo 內沒有改任何檔。

總結:最高等級是 major 一條(F1),另有三條 minor。
