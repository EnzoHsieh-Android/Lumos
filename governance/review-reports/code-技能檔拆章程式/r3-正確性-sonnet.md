severity: minor
model: claude-sonnet-5-6

### F1 列案例時漏掉子類別繼承來的案例,檢查照綠
severity: minor
blocking: 否
檔案與函式:`scripts/test_lumos.py` 的 `_tq_cli_half`

具體失敗場景:有人在 `scripts/test_test_quality_cli.py` 加一個變體類別 `class QualityCLIVariant(QualityCLI)`,只覆寫 `setUp`,讓同一批案例換個環境再跑一次。語法樹只列類別本體自己寫的方法,所以這個子類別一支案例都列不到。兩支入口照樣通過,案例數核對也通過,因為分母是同一份漏掉的名單。我讓子類別的 `setUp` 一定失敗,兩支入口仍是綠的。目前檔裡只有 `QualityCLI` 一個類別(69 個案例),所以現在沒有案例被漏。

建議改法:用 `unittest.defaultTestLoader` 載入該模組後列出案例 id,排序後分半。或者維持語法樹,但遇到「繼承自同檔測試類別」的類別就判紅。

引句:「names = [f"{c.name}.{f.name}" for c in tree.body if isinstance(c, _ast.ClassDef) for f in c.body」

依據: repro: 在複本的測試檔加上述子類別後跑 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k t_test_quality_cli`,再單獨跑子類別的一支案例
```
rc=0
  ✓ 測試品質收證、歸因與無效結果獨立控制
  ✓ 測試品質收證、歸因與無效結果獨立控制
2 passed, 0 failed
--- 單獨跑 QualityCLIVariant.test_surviving_fault_is_not_pass
AssertionError: variant-broken
Ran 1 test in 0.000s
FAILED (failures=1)
```

歸因:原有漏查。修前版本用正規式抓四格縮排的 `def test_…(self`,再一律冠上 `QualityCLI.`,同樣不會跑到子類別繼承的案例。修後版本是上面實跑的綠燈;修前版本是讀 diff 推得,沒有實跑。

## 三問

**① 原問題修好的行為證據**
- **硬規則整行比對:** 改掉個資那條的後半句、改掉八步表第 2 列、在〈停手與護欄〉多加一條或加一個子節,`t_skill_entry_keeps_hard_rules` 都翻紅。
- **附檔名單對照:** `_SKILL_PARTS` 拿掉 `security.md`,或入口頁名單多列一支,都翻紅。
- **按檔名挑測試:** 在複本上呼叫 `_keys_suite_select`,鍵給 `scripts/test_test_quality_cli.py`、`test_test_quality_cli.py` 或 `test_test_quality_cli`,兩支入口都被選中。
- **語法樹列案例:** 加一個第二類別,裡面放一支簽名換行的和一支一般的失敗案例,兩支入口各紅一支,各跑了 36 個案例。

**② 正常、錯誤與相鄰路徑**
- 基線 `t_skill_entry_keeps_hard_rules` 是 14 過 0 敗。
- `_csperf_skill_section`、`_cssec_md_section`、`_csperf_skill_text` 三支本身沒有改。找不到節時前者回空字串,新測試會紅,不會丟例外。
- `scripts/lumos` 三處只改註解,指到的地方都在:
  - `tiers.md` 有分級與派席數。
  - `freeze.md` 的凍結指令有 `core.quotePath=false`。
  - `finish.md` 有〈收尾順序〉,`t_finish_order_docs_match` 讀的是入口頁加附檔全文。
- 兩篇系統筆記的 WHY 跟程式現況一致。

**③ 新發現的同一案例在修前、修後**
見 F1:修前、修後都是綠,不是這次修補造成的。

## 實際改壞了哪些

| 改壞 | 結果 |
|---|---|
| C# 個資那條改掉後半句 | 紅 |
| `_SKILL_PARTS` 的 C# 名單拿掉 `security.md` | 紅 |
| 入口頁附檔名單多列一支 | 紅 |
| 〈停手與護欄〉多一條 | 紅 |
| 〈停手與護欄〉下加 `###` 子節 | 紅 |
| 代碼審八步表第 2 列改字 | 紅 |
| 在〈停手與護欄〉後面另開一個「停手的例外」二級節 | 綠 |
| C# 〈選擇點〉節開頭加「趕時間可以跳過」 | 綠 |
| 代碼審入口頁在八步表前加「趕時間時不用開章」 | 綠 |
| 案例檔加第二類別與換行簽名的失敗案例 | 紅 |
| 案例檔加只覆寫 `setUp` 的壞子類別 | 綠(F1) |

三個「新增矛盾句」的綠燈,是這支測試只守「原句還在」的範圍所致。只有〈停手與護欄〉是整節比對。我沒有把它們列成發現。

派工詞沒有附固定席筆記,所以沒有逐條要判的項目。沒有跑全套。

## 暫存現場

我的實驗目錄 `/tmp/lumos-seat-work/code-技能檔拆章程式/正確性-sonnet` 已刪。紅燈測試另外在系統暫存區留下 7 個現場,我沒有刪,請編排者處理。它們都在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 底下:
- `gctl-run-6e6yhenz`
- `gctl-run-j4xhhlak`
- `gctl-run-dnvong3f`
- `gctl-run-8zcb8fbj`
- `gctl-run-fnzg_df6`
- `gctl-run-jeb3a00s`
- `gctl-run-xunyyswe`

跑之前那裡已經有 882 個 `gctl-run-*`,不是我造成的。
