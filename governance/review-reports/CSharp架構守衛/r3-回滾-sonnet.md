severity: minor

我已逐節讀完 r3-snapshot.md 的〈回退〉、範圍 1、範圍 5 和〈實測〉H8–H10。第三輪回滾席沒找到會做出錯行為的問題(沒有 major 以上)。

## 我實跑了什麼
- **範圍**:用主線 b8434b27a 的 `scripts/lumos`,對上工作樹的 `scripts/lumos`。主線複本我放在臨時目錄,並配上主線的 Android 資料檔,資料檔本身與工作樹相同。
- **Android 錯誤訊息與 rc**:我比對了 18 種情境,包括缺開關、`--root` 不合法、一段範圍、`--node ''`、`--node Systems/none`、範圍底下沒檔、重複範圍、純資源範圍、`.java` 加 `.kt` 混合範圍、`--root com.class.string`。
  - 17 種的輸出與 rc 逐字相同。
  - 不同的只有 3 種,spec 都已寫明:`--node none` 現在擋下(rc 0 變 rc 2,要人裁第 21 項)、`--node None` 的擋下訊息換成講原因、`--events none` 對 android 的擋下訊息換字。
- **預覽那一行**:`--legacy new-only` 不帶 `--print` 時,舊檔清單那行多了「各棧共用…不要整份覆蓋」。這與 spec 的 H9、S43 一致。
- **消費專案產物與舊工具**:我用新工具產出 C# 的節點、`arch_targets` 宣告和舊檔清單(四層範圍、new-only),交給主線版 `lumos lint`,結果 `0 問題`。這支持「已採用專案的產物退版後仍讀得懂」。

## 沒查完
- **320 份新舊輸出比對我沒跑完**:我自己的重跑腳本(五組範圍加開關組合,逐位元組比)跑超過時限。我在逾時時中止它,沒有拿到完整結果。所以 H10 的「288 份相同、32 份只差 H9 那一行」我不能確認或否定。
- **H10 的補證**:我只做了上面那 18 種錯誤情境,外加預設開關組合的 new-only 預覽,那一行的差異與 spec 完全吻合。
- **混用情境只驗了一半**:本機新版加 CI 舊版,我只驗了舊 `lint` 讀新產物。`bound-tests` 與 arch-align 對 C# 宣告的行為我沒驗。
- 我沒跑 dotnet,也沒跑 `-k arch_template` 測試子集。

## 發現

### 1. 〈回退〉的殘留核對清單漏了 arch-alignment-lens
- **位置**:〈回退〉的「圖譜」那一條。
- **問題**:功能提交改了 `Systems/arch-alignment-lens.md` 兩處,都指到 `[[Systems/csharp-arch-template]]`。範圍 5 第 350 行有列這篇,但〈回退〉的圖譜條目沒列。
- **後果**:用 `git revert` 整份還原時會自動帶回,不受影響。若有人照那份清單手動核對,會漏掉這篇,留下一條指向已刪節點的連結。
- **佐證**:file: `docs/lumos-toolchain-knowledge/Systems/arch-alignment-lens.md`。`git diff b8434b27a` 在該檔有兩處 hunk(原約 64 行與約 98 行),都新增了指向 csharp-arch-template 的句子。
- 引句:「圖譜:沒有 `Systems/csharp-arch-template`;`Systems/android-arch-template` 沒有 SEE 裡的 C# 連結與兩行 WHY(查表、防呆),`responsibility` 是原句。」
severity: minor
- blocking: 否。反向還原本身會還原這篇,清單只是核對用;不改,實作者也不會做出壞系統。

### 2. 〈回退〉沒講上線後別的提交改了同幾支檔時反向還原會衝突
- **位置**:〈回退〉第二條「整份回退」,以及「anchor-baseline 回到還原前那一筆」那句。
- **問題**:功能提交同時動了 `scripts/lumos`、`scripts/test_lumos.py`、`governance/anchor-baseline.json`,而 `anchor-baseline.json` 存的是 `scripts/test_lumos.py` 的雜湊。spec 說反向還原「一次到位」,又說基準檔「回到還原前那一筆」。這兩句只在功能提交是最後一個動這幾支檔的提交時才成立。
- **佐證**:file: `governance/anchor-baseline.json`。`git log` 顯示近期每個動測試檔的功能提交都改過這個檔的 `scripts/test_lumos.py` 那一行與 `approved_at`、`note`。上線後別人再改測試檔,`git revert` 會在這幾支檔上衝突。「還原前那一筆」的雜湊也會是舊的。
- **補救**:退版時應以還原後的測試檔現況重新 `anchor approve`,而不是信還原帶回的那筆。
- **簽核要求**:簽核需要使用者那次對話裡的核可,spec 沒寫。
- 引句:「`governance/anchor-baseline.json` 回到還原前那一筆(反向還原會帶回;之後重新 `anchor approve`)。」
severity: minor
- blocking: 否。後面本來就寫了還原後要重新 `anchor approve`,補一句「衝突時以現況重簽」即可。

### 3. 反向還原會連審查期間 append 的治理日誌一起退掉
- **位置**:〈回退〉第二條。
- **問題**:功能提交含 `docs/.canary-log.jsonl` 與 `docs/.governance-log.jsonl` 的新增行,`git diff b8434b27a --stat` 顯示分別 +18、+14。這是 append-only 的日誌。整份還原後,這個功能的審查帳會從日誌消失;若日誌後來又有別的提交 append,還會衝突。
- **spec 現況**:spec 只寫了卷證與基準檔,沒提這兩個日誌。
- **佐證**:file: `docs/.canary-log.jsonl`、`docs/.governance-log.jsonl`。
- 引句:「功能提交把程式、資料檔、測試、圖譜、`governance/anchor-baseline.json` 放在一起,反向還原一次到位」
severity: minor
- blocking: 否。這只影響審計痕跡,不影響功能;補一句「日誌行保留、不隨還原退掉」就夠。

## 風險類逐類答

- **守衛面,上線那一刻 Android 專案看到什麼變了**:實測只有三處(上面第二段),都已寫進 spec 並列為要人裁第 21 項。其中 `--node none` 是 rc 0 變 rc 2,是唯一的行為變動。
- **退版後誰的架構測試會壞**:無。產出的 C# 測試專案與 `LegacyList.cs` 是消費專案自己的檔,不讀工具鏈的任何程式。
  - 消費專案手上殘留的 `csharp-arch-target.md`:spec 已寫處理方式。
  - 重產會不會蓋掉人手改過的舊檔清單:主線 Android 本來就有這個問題,spec 靠預覽那句話提醒,並已寫明沒有機械防線(回頭條件 2027-03-05)。
  - 資料檔改版後規則名稱或編號變動:產出不帶版本註記,spec 的〈不做〉已承認。
- **併發**:無,產生器只讀不寫,spec 說的也一致。
- **新舊版混用**:舊 `lint` 讀得懂新產物(已實跑)。其餘混用面見上面「沒查完」。

## 總結
最嚴重 severity 是 minor,3 條,blocking 共 0 條。

臨時目錄已用字面指令刪除。
