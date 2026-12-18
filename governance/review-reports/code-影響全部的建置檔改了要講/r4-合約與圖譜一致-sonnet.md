severity: minor

我在複本裡實際造了一次擋下,印出的原因句與 `_E2E_UNLISTABLE_FIX` 跟計劃〈擋下訊息〉三段引句逐字相符。`t_gradle_buildish_name`(59 項)、`t_e2e_gate_say_build_files`(60 項)、`t_e2e_gate_buildsrc` 實跑全過。找到 4 條小問題,都是文件與程式或文件自己對不上,沒有筆記宣稱會擋而程式不擋的地方。

### F1 〈代碼審第三輪折入〉總條數算錯
severity: minor
blocking: 否 — 只是筆記數字不一致,不影響行為。
- 計劃〈實作紀錄〉〈代碼審第三輪折入〉寫「共 9 條:正確性 1 條重大 1 條小,架構對齊 1 條小,筆記 7 條小」。1+1+1+7 等於 10,不是 9。
- 佐證:`file: docs/.canary-log.jsonl` 的 r3 紀錄 `findings_set` 是 F1、F2、A1、G1 到 G7,共 10 筆。
- 「58 處」(55 紅加 3 沒紅)、「21 處」(5+11+5)、「五條改六條」三處的前後數字都一致。
引句:「三位審查員(正確性、架構對齊、筆記對程式)看第二輪的修補差異,共 9 條:正確性 1 條重大 1 條小,架構對齊 1 條小,筆記 7 條小;全部折入。」

### F2 〈擋下訊息〉說「接下來」一律印「改檔名那一句」,程式只在有寫不進清單的檔時才印
severity: minor
blocking: 否 — 文件與程式不一致,不影響行為。
- 計劃〈擋下訊息〉的 `_cl_say_e2e_block` 與 `_cl_say_e2e_next` 那一條寫:結果帶 `uncovered_build_files` 時,「接下來」印兩種補法、改檔名那一句與合主線那一行。
- `_cl_say_e2e_uncovered` 只在 `unlistable_build_files` 存在時才印出口那一行。測試 `t_e2e_gate_say_build_files` 也斷言檔名寫得進清單時沒有「寫不進去」那一句。
- 計劃預期值表 S4 第一列同樣寫「沒有『寫不進去』那一句」,跟這一條互相矛盾。這是原本固定一句設計留下的過期寫法。
- 佐證:`file: scripts/lumos:105770` 的 `_cl_say_e2e_uncovered` 把出口那一行放在 `if rep.get("unlistable_build_files")` 底下。
引句:「結果帶 `uncovered_build_files` 時,「在意的原因」印「這次改到的建置檔不在驗收設定裡,工具分不出它影不影響 App」,「接下來」印上面兩種補法、改檔名那一句與合主線那一行」

### F3 `android-e2e-acceptance` 第一條 WHY 新寫的內容,綁的測試守不到
severity: minor
blocking: 否 — 綁定與主張不對齊,守這件事的測試在別條 WHY 上。
- 摘要行「non_app_dirs 的一項只管到底下的下一個模組資料夾(有建置檔的資料夾,或 git 根以外的建置根)為止」,代價也寫了 buildSrc 與其他建置根第一次改到會被擋。這一行綁 `[test:t_e2e_gate_uncovered_module]`。
- 打開 `t_e2e_gate_uncovered_module`,它沒有任何 `buildSrc`、`build-logic` 或只有設定檔的資料夾的列(計劃也寫明它的輸入不改)。
- 真正守「一項只管到下一個建置根」的是 `t_e2e_gate_buildsrc`,但它只綁在另一條 WHY 上。
引句:「它的一項只管到底下的下一個模組資料夾(有建置檔的資料夾,或 git 根以外的建置根)為止」

### F4 stale 的「五條」,以及「六種」沒同步到說明檔
severity: minor
blocking: 否 — 措辭殘留與列舉不一致。
- 計劃說「五條四處改成六條」,但 `t_gradle_buildish_name` 的 docstring 仍寫「五條各自的正反例」(`file: scripts/test_lumos.py:24294`)。
- 計劃、系統筆記、總路線與 `Android端到端驗收_計劃` 都已列「相依鎖定檔」。兩份 README 的已知缺口與 `skills/lumos-android-evidence/SKILL.md` 仍只寫「Gradle 檔、設定檔、版本目錄」。這三處有「這類」兩字,不算錯,但列舉跟其他五處不齊。
- 中英 README 兩句意思一致,都含「刪掉或換成符號連結」。
引句:「還漏的是直接放在專案根目錄、這次被刪掉或換成符號連結的這類建置檔、建置檔以外不屬於任何模組的檔」

### 其餘逐項核對,沒有問題
- **六條的數字**:`_gradle_buildish_name` 的分支是六組,跟〈名詞〉的六條對得上。
- **預期值表**:我手算並對照 `t_e2e_gate_build_files` 與 `t_e2e_gate_buildsrc` 的列,共 20 多列都對,包含相依鎖定檔兩列與 `settings-gradle.lockfile`。測試實跑全綠。
- **〈依據來源〉Gradle 鎖定檔那一列**,四項說法都查得到:
  - 每個專案資料夾放 `gradle.lockfile`,buildscript 的是 `buildscript-gradle.lockfile`,出自 current 版鎖定頁。
  - 6.4 以前的舊格式放 `gradle/dependency-locks`,出自第 9 版升級指南。
  - 「Gradle 10 起不再讀舊格式」,出自第 9 版升級指南。
  - 設定檔的鎖定檔檔名帶 `settings-` 開頭、單一檔格式用不了,出自 6.8 版鎖定頁。
  - `settings-gradle.lockfile` 這個檔名官方沒有,筆記也如實寫成「照形狀放寬」。
- **「刪掉或換成符號連結」只在 git 根不出聲**:測試列確認,放在子資料夾建置根裡的會落回模組那一擋、照樣擋。

附加段:沒有附加段。

最嚴重等級 minor,blocking 共 0 條。
