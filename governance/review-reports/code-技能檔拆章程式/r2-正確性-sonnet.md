severity: major
claude-sonnet-5-6

### F1 代碼審目錄頁的硬規則只釘半句,把「攤給人裁」改掉照樣全綠
severity: major

- **blocking**:是
- **檔案與函式**:`scripts/test_lumos.py` 的 `_CL_ENTRY_RULES`、`t_skill_entry_keeps_hard_rules`
- **具體失敗場景**:有人精簡 `skills/lumos-code-loop/SKILL.md`〈停手與護欄〉,把「攤給人裁(附結論)」改成「然後自己決定要不要加開一輪」。到頂要交給人裁這道護欄就沒了,相關測試仍全綠。原因是 C# 那邊釘整行,代碼審這邊只釘片段,而這行的片段只到「到頂沒過 → 停」。另一支 `t_manuals_world_direction_sync` 只要求同一行有「先查方向」。
- **建議改法**:比照 C# 那份,把〈停手與護欄〉三條整行釘死;至少要把「攤給人裁」列進名單。

引句:「# 代碼審目錄頁自己要有的幾句(每次都會讀到的只有這一頁)」

依據: repro: 在複本把 `判不準照實寫),攤給人裁(附結論)。` 換成 `判不準照實寫),然後自己決定要不要加開一輪。`,再逐支跑 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k <名>`
```
== t_skill_entry_keeps_hard_rules
14 passed, 0 failed
== t_manuals_world_direction_sync
28 passed, 0 failed
== t_skill_reference_pointers_resolve
3 passed, 0 failed
```
`grep -c "攤給人裁" scripts/test_lumos.py` 得 0。

歸因:修補造成(新守衛不完整)。修前 `530baf3a7` 做同一個改壞,`t_manuals_world_direction_sync` 也是 28 passed,當時沒有入口頁守衛。這支守衛是本次修補新增的,宣稱釘住硬規則,但沒有涵蓋這一句。

### F2 收證工具測試拆兩支後,推送前的關鍵字子集挑不到它們
severity: minor

- **blocking**:否
- **檔案與函式**:`scripts/test_lumos.py` 的 `_tq_cli_half`、`t_test_quality_cli`、`t_test_quality_cli_b`
- **具體失敗場景**:只改 `scripts/test_test_quality_cli.py` 後推功能分支。`--suite keys` 用的關鍵字是檔名 `test_test_quality_cli`,只比對 `t_` 函式本身的原始碼。檔名現在只出現在輔助函式 `_tq_cli_half`,兩支入口都沒提到,所以本機一支都不跑。PR 的 CI 全套仍會抓到。
- **建議改法**:兩支 `t_` 的 docstring 各寫一次 `scripts/test_test_quality_cli.py`。

引句:「t_test_quality_cli 的另一半案例。」

依據: repro: 在修前、修後兩份複本各呼叫 `_keys_suite_select(tests, ['test_test_quality_cli'])`,只列名字含 `test_quality_cli` 的
```
修後 f405780487: ['test_test_quality_cli'] [] 1 []
修前 530baf3a7e: ['test_test_quality_cli'] ['t_test_quality_cli'] 2 []
```

歸因:修補造成,兩版輸出如上。

### F3 用正規式列案例,換行寫的簽名會被靜默漏跑
severity: minor

- **blocking**:否
- **檔案與函式**:`scripts/test_lumos.py` 的 `_tq_cli_half`
- **具體失敗場景**:新增案例寫成 `def test_x(` 換行再接 `self,`。正規式抓不到它,兩支都不跑它,案例數檢查也用同一份漏掉的名單,所以照綠。目前 69 支全部抓得到,這個檔的寫法也不太會換行。
- **建議改法**:改用 `unittest.defaultTestLoader.getTestCaseNames` 列案例,或另外斷言名單長度等於載入器算出的案例數。

引句:「names = _re.findall(r"(?m)^    def (test_\w+)\(self", (root / "scripts/test_test_quality_cli.py").read_text(encoding="utf-8"))」

依據: repro: 在複本的 `QualityCLI` 尾端加一支換行簽名、內容是 `self.fail("boom")` 的案例,跑 `-k t_test_quality_cli`
```
修後: 2 passed, 0 failed
修前: AssertionError: boom / FAILED t_test_quality_cli(1 條斷言) / 0 passed, 1 failed
```

歸因:修補造成,兩版輸出如上。

### F4 C# 附檔名單沒有守衛,少列一支就靜默少查
severity: minor

- **blocking**:否
- **檔案與函式**:`scripts/test_lumos.py` 的 `_SKILL_PARTS`
- **具體失敗場景**:代碼審那份名單有「每一章都在目錄頁的表裡」守著,C# 這份沒有。從名單拿掉 `choice-points.md`,再在那支檔裡寫「可以把 `sgconfig-unwired.yml` 也寫進去」,負向檢查照綠。名單完整時同一句會紅。
- **建議改法**:加一條斷言:入口頁「什麼時候讀寫在下面同名各節」的那幾支附檔,都要在名單裡。

引句:「_SKILL_PARTS = {"skills/lumos-code-loop/SKILL.md": _CL_CHAPTERS, "skills/csharp-idioms/SKILL.md": ("security.md", "performance.md", "choice-points.md")}」

依據: repro: 做上述兩處改壞後跑 `-k t_csharp_idioms_skill`
```
105 passed, 0 failed
```
對照:名單完整、只塞那句時,`-k t_csharp_idioms_skill_no_contradiction` 是 3 passed, 6 failed。

歸因:修補造成(名單是本次新增的單源,沒有配守衛)。修前負向檢查只讀入口頁,這支附檔本來就沒被查,所以不是退步。

### F5 `scripts/lumos` 還有一處指路沒改到新的章
severity: minor

- **blocking**:否
- **檔案與函式**:`scripts/lumos` 第 50865 行附近,`_FINISH_ORDER` 的註解
- **具體失敗場景**:註解仍寫「兩份手冊(lumos-code-loop SKILL 與 lumos-project-notes 06)的〈收尾順序〉節」。那一節現在在 `finish.md`。照註解去 `SKILL.md` 改短句的人找不到那一節。
- **建議改法**:改成 `lumos-code-loop 的 finish.md`。

引句:「壓,壓的時機照 lumos-code-loop 的 old-snapshots.md」

依據: file: `scripts/lumos:50865`

歸因:原有漏查。引句是本次改過的同類指路之一;這一行在修前、修後內容相同。

## 三問

**① 原問題(內容搬走、檢查對象沒跟著搬)的行為證據**
- 在 `choice-points.md` 塞矛盾句,`t_csharp_idioms_skill_no_contradiction` 會紅(6 條),表示負向檢查確實讀到了附檔。
- 修補後相關子集基線全綠:
  - `t_skill_entry_keeps_hard_rules` 14 項
  - `t_skill_reference_pointers_resolve` 3 項
  - `t_csharp_idioms_skill` 105 項
  - `t_csharp_rulepack` 406 項
  - `t_code_loop_freeze_cmd` 12 項
- 缺口是 F1 和 F4。

**② 修補處的正常、錯誤、相鄰路徑**
- `check.py` 的 `skill` 只收清單:唯一的呼叫端傳的是清單或 `None`,沒問題。
- `t_test_quality_cli` 的條款綁定(含 Android 防竄改計劃的 S19):那幾條改壞有些只由 `_b` 那半的案例抓。因為 `run_cmd` 的 `-k` 是子字串比對,`--list -k t_test_quality_cli` 列出兩支,綁定仍然兩半都跑。這點靠命名前綴成立,日後改名要注意。
- 指路檢查認「〈甲〉與〈乙〉」:自帶案例通過。

**③ 新發現在修前、修後的結果**
- F1:修前綠、修後綠。
- F2:修前選得到、修後選不到。
- F3:修前紅、修後綠。
- F4:修前本來就沒查那支附檔。
- F5:修前、修後相同。

## 實際改壞過的項目

| 改壞 | 結果 |
|---|---|
| 到頂護欄改成自己決定 | 綠(F1) |
| 附檔 `choice-points.md` 塞矛盾句 | 紅 |
| 名單拿掉一支附檔,同時在那支塞矛盾句 | 綠(F4) |
| 加一支換行簽名的必敗案例 | 修後綠、修前紅(F3) |
| 關鍵字挑測試(修前後對照) | 修後挑不到(F2) |

固定席筆記:派工詞尾端沒有附,所以沒有逐條判。

## 清理與殘留
- 我的實驗目錄 `/tmp/lumos-seat-work/code-技能檔拆章程式/正確性-sonnet` 已刪。
- 我有兩次紅測試(附檔塞矛盾句、修前複本的換行案例),可能在系統暫存區留了 `gctl-run-*`。
- 同一時段那裡有別的現場,我無法從內容分辨哪些是我的,所以沒刪。近 15 分鐘內的候選都在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 底下:
  - `gctl-run-rxe1wl61`
  - `gctl-run-a1jp1z8f`
  - `gctl-run-asnpgczq`
  - `gctl-run-6evlsnc_`
  - `gctl-run-bkpgirm7`
  - `gctl-run-9iuonlj4`
