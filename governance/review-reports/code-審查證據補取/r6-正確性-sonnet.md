severity: minor

重大問題(Windows 上半截檔一份都沒補、記錄卻刪掉)在模擬環境下確認修好。沒找到 major 以上的問題;另有兩條 minor。

## F1 新的擋下訊息教人照貼的取回指令,路徑含空白就跑不起來

severity: minor
blocking: 否
引句:「只寫了一半的:git -C {self.root} checkout -- <檔> 取回;你改過的留著。」
file: `scripts/evidence_sparse.py:182`
依據: repro: 在路徑含空白的小 repo(`…/正確性-sonnet/sp ace`)放一份改過的證據與待補記錄,跑 `prose-lint`,再照訊息的指令貼上

```
擋下:[證據補取] 上一次補取證據沒做完,這幾份跟版本庫的不一樣,分不出是只寫了一半還是你改過的(都沒動):
    governance/review-reports/x/a.md
  只寫了一半的:git -C /private/tmp/…/正確性-sonnet/sp ace checkout -- <檔> 取回;…
rc=2
--- 照訊息照貼
fatal: cannot change to '/private/tmp/…/正確性-sonnet/sp': No such file or directory
rc=128
```

1. 輸入:工作樹路徑帶空白,記錄裡有一份判不出來的檔。
2. `_finish_half` 組訊息時 `self.root` 沒加引號。在這個狀態下每支指令都被擋,照貼的救法卻失敗。
3. `t_evsp_cannot_tell_blocks` 抓不到:它只比對 `git -C {root} checkout -- ` 這段字串在不在,實際取回是另外用引數清單執行。
4. 同一支檔另外兩處訊息(目錄模式轉換、全部取回)也沒加引號,那兩處是修補前就有的。

歸因:有證據的修復回歸。這句訊息是本次修補新增的;修前版本跑 `-k evsp_cannot_tell`,第一條斷言是紅的,沒有印出這句。

## F2 計劃的範圍節仍描述已拿掉的復原做法

severity: minor
blocking: 否
引句:「判不出來(使用者改過、換行以外的內容轉換、路徑中間有捷徑)或記錄讀不懂就擋下,記錄留著,不猜」
file: `docs/lumos-toolchain-knowledge/Projects/審查證據不隨工作區取出_計劃.md:79`
依據: file: `docs/lumos-toolchain-knowledge/Projects/審查證據不隨工作區取出_計劃.md:79`

1. 第 79 行仍寫「放回「沒取出」的記號後刪掉;別的檔不動」。
2. 同一篇的 S31、S33 與家節點(上面引句)寫的是:直接用版本庫原文補寫、不改索引;判不出來就擋下。
3. 照第 79 行實作會違反 S31。第 246 行的審查紀錄有寫這個做法已拿掉,但範圍節沒改。

歸因:有證據的原有漏查。第 79 行不在本次修補差異裡,所以修前就存在。

## 上一輪修補的三問

**①原問題修好了嗎**

做法:在複本把 `scripts/lumos` 與 `scripts/evidence_sparse.py` 換回 e67ba942,測試檔維持 4c1f4dd6,跑完再換回。

| 指令 | 修前 | 修後 |
|---|---|---|
| `-k evsp_recover` | 4 過 3 紅 | 全過(含在整組) |
| `-k evsp_half_written` | 7 過 2 紅 | 全過(含在整組) |
| `-k evsp_cannot_tell` | 0 過 3 紅 | 全過(含在整組) |
| `-k t_evsp`(整組) | 未跑 | 263 過 0 紅 |

| 案例 | 修前紅在哪 | 判定 |
|---|---|---|
| g1 反斜線路徑 | 檔仍是半截的 `甲/r1` | 已修復。只用 `ntpath` 模擬,沒有 Windows 真機 |
| g1、g3 判不出就擋下 | 沒擋 | 已修復 |
| g2 完整的 CRLF 唯讀檔 | `Permission denied` | 已修復 |
| g3 混合換行 | 停在 `…thre` | 已修復 |
| g4 監看程式 | 監看程式被執行 | 復原與模組列檔路徑已修復 |

**②正常、錯誤與相鄰路徑仍成立嗎**

- 以下靠 263 條通過佐證:完整工作樹從入口走不叫 git、完整與瘦身兩版輸出相同、補不到時擋下、索引鎖還在時復原、捷徑指到的外部檔不動。
- 「修前整組通過」是作者的說法,我沒有重跑。
- 行為改變:記錄裡有使用者改過的檔時,以前放行,現在每支指令都擋。這是 S33 的要求,刪掉記錄就照跑。
- `_git_untrusted_c` 現在套到模組的每個 git 呼叫,包括 `sparse-checkout add`。它只關監看程式、掛鉤與外部 diff,整組測試沒有因此紅。
- 本次 repo 的證據索引只有 100644 與 100755,沒有版本庫追蹤的捷徑檔,大小寫與 Unicode 折疊後也沒有撞名。所以新的「擋下」不會被這兩種情況誤觸。

**③新發現在修前、修後各是什麼**

- F1:修前沒有這句訊息,修後有且貼上失敗。
- F2:修前修後都在。

## 證據包與 pitfalls 逐條判定

- 誤報: E58048881937f 理由:第 347 行是排隊拿鎖的輪詢 `time.sleep(0.1)`,有 60 秒上限。
- 誤報: Eaf7ca43ecd50 理由:`global _EVIDENCE_RC` 在單一程序的命令列工具裡,併發依派工說明在範圍外。
- 誤報: Efd5da2dd1c6e, E876b46d7022a, Ef346573f6e5f, Eec3e726527a6, Ec13ee3166176 理由:本次修補沒有新增事件迴圈、網路呼叫、並行或整包讀檔。復原只對記錄裡的檔逐份讀,只有內容編號對不上的才另開一次 `cat-file`,表態記錄的說法我沒找到反例。

## 固定席節點

- `lumos-cli-read`、`lumos-cli-lifecycle`、`guard-kill`、`design-loop` 的合約行:不影響。修補只動證據復原與它的 git 參數,沒碰 search 濾網、re-inject、guard kill 離開碼或處置閘。
- `pitfalls-code-loop`、`回合結束寫法檢查`:不影響。擋下的固定開頭與離開碼沒變。
- `slim-gen`、vendored 測試事故:修補差異沒碰相關檔。
- 只列名的其他節點:沒有逐篇讀,未驗。

## 角色卡

- be-api-compat:新增一種擋下情形,離開碼(2,推送掛鉤指令為 1)與行首標記照舊,掛鉤讀得懂。舊版留下的記錄格式沒變,新版讀得懂。
- be-authz:本工具沒有端點,不適用。

## 與這次修補無關或未驗

- `_evidence_gate_no_module` 與 `_evidence_index_bytes` 叫 git 沒帶不信任目錄的參數,監看程式在那兩條路可能仍會執行。這是讀碼推測,沒實跑;與這次修補無關,嚴重度 minor。
- 開換行轉換時,若半截檔斷在第一個換行之前,會補成版本庫的 LF 原文而不是 CRLF。這是讀碼推測,修前的取用順序相同。
- 沒驗:Windows 真機與 junction、`governance` 那一層是捷徑的情形。
- 暫存:我的複本目錄已照指定指令刪除。修前對照的紅測試在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 留下現場,能確認是我的有 `gctl-run-2ny_vc3s` 與 `gctl-run-zo8684fe`。`evsp_recover` 那次的目錄名沒認出來。這些在我獲准刪除的範圍外,請編排者處理。

結束
