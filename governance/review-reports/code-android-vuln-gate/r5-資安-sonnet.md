severity: minor

### F1 一個還沒修的缺口
severity: minor
blocking: 否
依據: repro: 原文暫存本機
```
(刪節:輸出暫存本機)
```
歸因:有證據的原有漏查

(這一段刪節過:講的是一個還沒修的缺口怎麼發生,原文暫存本機,指紋見 r3-r7-原文指紋.md。Oreo 代裁,待主人複核。)

### F2 一個還沒修的缺口
severity: minor
blocking: 否
依據: repro: 原文暫存本機
```
(刪節:輸出暫存本機)
```
歸因:有證據的原有漏查

(這一段刪節過:講的是一個還沒修的缺口怎麼發生,原文暫存本機,指紋見 r3-r7-原文指紋.md。Oreo 代裁,待主人複核。)

### 證據包逐筆
誤報: E849b47a95498, Ef0676b7270bf 理由:兩處都是 `with open(...)`,離開區塊就關檔,且屬資源類,不是資安洞。

### 三類逐項
- ①提示注入:F1、F2。
- ②讀寫與執行越界:已看,無。
  - 新的雲端步驟 `run: python scripts/test_lumos.py -k t_newproj_locking_real_gradle` 沒有任何 `${{ }}` 插值。
  - 新測試只用清單參數呼叫 `gradle`,不經 shell。建置目錄是 `mkdtemp` 新開的,裡面只有 repo 自己的範本和測試寫死的內容。
  - `gradle --version` 那次沒指定 cwd,但只問版本。
  - `gradle` 從 PATH 找,只有開關設了才會跑。
- ③非刻意繞過守衛:已看,無新洞。放寬的 `_GL_LOOSE_RE` 只會讓更多行照擋。

### 固定席節點
- `bound-tests-gate`(合約:綁定測試紅要擋):diff 只多一個雲端步驟和一行 WHY,沒改 `code-loop check`,不影響。
- `lumos-cli-lifecycle`(合約:sentinel 外的內容逐位元組保留):沒改注入函式,不影響。
- `guard-kill`、`lumos-cli-read`:diff 沒碰 `guard kill` 與 `search`,不影響。
- `套件漏洞閘`:解析只變寬、只會多擋,與宣稱一致。
- `kotlin規則包`、`回合結束寫法檢查`、`pitfalls-code-loop`、`code-loop守衛main-direct盲區`:這段改動沒碰它們描述的行為。
- 派工詞裡只列名的其他節點,我沒有逐篇讀。

### 已驗主張
- (刪節:還沒修的缺口,原文暫存本機)
- `_gl_parse` 對照:行首零寬空白、等號前空白兩種,修前抓不到套件,修後抓到並算正式路徑。行首多一個引號的,修前修後都抓不到。
- 測試 `t_vuln_gradle_odd_lines`(8 過)通過。另一支(刪節:還沒修的缺口,原文暫存本機)

### 未驗範圍
- 沒有跑真的 Gradle。`t_newproj_locking_real_gradle` 本機沒設開關,只驗了文字那一條。真跑要看雲端那一步,或由編排者代跑。
- (刪節:還沒修的缺口,原文暫存本機)
- 秘密掃描有 1 支檔沒掃到(太大或讀不到),我沒有另外確認是哪支。
- 全套測試沒跑。

我自己的臨時目錄已刪掉,工作樹沒有改動(只有派工前就在的 4 個未追蹤檔)。

最高等級:minor
