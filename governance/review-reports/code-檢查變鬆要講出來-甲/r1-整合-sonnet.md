severity: minor

結論:條款 S1–S4、S6–S9 綁的 8 支測試都存在(S5 屬於乙)。預期值表除 S5 外的每一列,在測試檔都找得到對應斷言。掛鉤的安裝清單有同時帶到 `_hookshared.py` 和 `_hookevent.py`。另有四處小的文件與現實對不上,其中一處伴隨一個沒寫出來的行為改變。

### F1 `context --recommend` 不再認 `LUMOS_RANK_*`,計劃卻寫離線評分只叫兩個指令
severity: minor
blocking: 否
依據: repro: 同一個小圖譜,分別用基準版(34c8f30)與本版(b801a14)跑 `context Systems/A --recommend --json`,各跑沒設與 `LUMOS_RANK_MOC_MULT=0`
```
base  沒設        MOC/收款 0.84,   Systems/B 0.6612
base  MOC_MULT=0  Systems/B 0.84,  MOC/收款 0.24
head  沒設        MOC/收款 0.84,   Systems/B 0.6612
head  MOC_MULT=0  MOC/收款 0.84,   Systems/B 0.6612   ← 旋鈕沒作用
```
引句:「離線評分只叫這兩個指令;批次那條也供派工給審查員的筆記用」

這句不是事實。`governance/eval/retrieval_eval.py` 的 `eval_related`(`--auto` 那條路)叫的是 `context --recommend`。它經 `_reco_fused` → `_rank_score_candidates` → `_rank_type_mult` 讀 `LUMOS_RANK_*`。

改動前這裡認環境變數,現在 `context` 沒有包 `_knobs_from_env()`,也不出聲。拿 `--auto` 做旋鈕對照的人會得到兩組一樣的數字,誤以為旋鈕沒有影響。這一面目前是 dormant、不擋任何東西,所以列 minor。

修法二選一:`context --recommend` 也打開開關;或把計劃依據表和 `retrieval-ranking` 那條 WHY 改成寫明這一面不再認。

### F2 技能說明教人設 `LUMOS_IMPACT_ABOUT=0` 取消加分,預設下這個設定沒有作用
severity: minor
blocking: 否
依據: file: `scripts/lumos:98391`
引句:「設 `LUMOS_IMPACT_ABOUT=0` 不加分(只對 `impact --file` 與 `search` 有效,推送的檢查不認)」

`ABOUT` 只在 `_impact_mark_about` 裡讀。這支只有在 `LUMOS_IMPACT_HOME=0` 時才會走到,而 HOME 預設是 1。

- 預設下設 `ABOUT=0` 什麼都不會變,同一列寫的「`about_hit` 者排前」也不會出現。
- `search` 根本不讀這個旋鈕。
- 既有測試 `scripts/lumos_tests/test_001_about_code.py:1141` 要測 `ABOUT`,就得先設 `LUMOS_IMPACT_HOME=0`。

這句在改動前就已經過時,但本次重寫了它,還加上「對 `search` 有效」。應改成「舊制(`LUMOS_IMPACT_HOME=0`)下才有意義」。

### F3 驗證紀錄宣稱驗過的範圍比測試實際做的大
severity: minor
blocking: 否
依據: file: `scripts/lumos_tests/test_loosened.py:97`
引句:「登記表上 16 個逐一設極端值,推送選出的合約測試」

同一句接著寫「每支檔有家」的判定也都跟沒設時一樣。實際上,逐一跑 16 個的只有合約測試選取。「每支檔有家」那段只設了 `LUMOS_IMPACT_BASENAME_MATCH="0"` 一個(第 97 行)。結果上沒有風險,因為那道閘只讀這一個旋鈕,但紀錄的說法沒有測試支撐。

同檔另一句說逾時的「負數…都真的跑過」。`-5` 只在直接呼叫 `_test_timeout()` 的那張表裡出現(第 203 行起);執行器實跑的清單(第 262 行)和合約測試實跑都沒有負數。

### F4 主程式裡還有註解說旋鈕能整個關掉或當逃生口
severity: minor
blocking: 否
依據: file: `scripts/lumos:97967`
引句:「筆記裡把 `LUMOS_IMPACT_HOME=0`、`LUMOS_IMPACT_HARD_PIN=0` 寫成退回舊制的手段。改完後推送、批次推筆記與派工給審查員的筆記都不認」

計劃說筆記一起改了,但主程式的說明字串沒跟上:

- `_impact_about_max` 的 docstring(97967 行)仍寫「真要整個關掉有專用旋鈕 LUMOS_IMPACT_HOME=0」。現在只有 `impact --file` 與 `search` 認。
- 反查函式的 docstring(97466 行)與 97481 行寫 `LUMOS_IMPACT_BASENAME_MATCH` 的「0=逃生」,沒提推送的檢查不認。

接手的人照著註解設,推送行為不會變。

### 看過、沒問題的
- **條款與預期值表**:S1–S4、S6–S9 的測試名都在 `test_loosened.py`。表中各列(除 S5)都有對應斷言。單次略過是 13 個名字、15 個現場,例外名單 10 個,跟計劃一致。
- **掛鉤敘述對程式**:三份掛鉤相關筆記寫的讀開關位置、只講一次的條件、`off` 不被 `ok` 蓋掉,都跟程式一致。
- **安裝與更新**:全域掛鉤的複製清單 `_GLOBAL_CLAUDE_HOOKS` 同一輪帶 `stop-lint-hook.py`、`_hookshared.py`、`_hookevent.py`,兩份隨附檔清單也都列了這兩支共用檔。若只有 `_hookevent.py` 是舊的,`record_off` 匯入失敗會退成每次都講,不會安靜。
- **推送時看得到點名**:推送掛鉤叫 `spec-gate --push-check` 和 `--choice-only` 兩條路,輸出都直接到錯誤輸出,不經轉印樣式過濾。
- **其他文件**:README、`skills/`、`scripts/templates/`、Systems、Issues 沒找到仍把收工掛鉤被關寫成安靜、或把健檢寫成能用 `LUMOS_IMPACT_ABOUT` 關的句子。`LUMOS_TEST_TIMEOUT=0` 的既有用法仍然有效。`governance/eval/retrieval_eval.py` 走 `impact --file` 與 `search` 的部分照常認旋鈕。

### 圖譜固定席
- **`bound-tests-gate`(合約:固定席上的合約測試逐支真跑,紅就擋)**:不影響。時限讀法改了,沒設時仍是 180 秒;空字串從不限時變成 180 秒,方向偏嚴。旋鈕不再能讓固定席少選。
- **`lumos-cli-read`(合約:search 預設排除 superseded)**:不影響,指令分派只多包一層旋鈕開關,過濾沒動。
- **`測試假綠形態`(合約:還原翻紅釘要配前置斷言)**:不影響。新測試各段有「★前置★」或「★對照★」斷言。
- **`code-loop守衛main-direct盲區`**:不影響,推送掛鉤只改了轉印樣式。
- **`graph-sync-coverage`、`回合結束寫法檢查`、`掛鉤存活事件`、`測試執行器`**:筆記與程式一致。
- **只列名的節點**:不在本席逐條範圍。

我沒有跑任何 `t_` 測試;作者宣稱的 36 處改壞也沒有重驗。實驗用的臨時目錄已刪除。
