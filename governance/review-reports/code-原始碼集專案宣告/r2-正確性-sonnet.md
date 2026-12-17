severity: minor

這一輪沒有找到會答錯的輸入,也沒有測試抓不住而別處也抓不住的具體錯。我找到兩處守衛的盲點,各自都有別的測試兜著。暫存目錄已刪(含我造出的十個 `gctl-run-*` 現場)。沒有附加段(派工詞尾端沒有固定席節點;機器附加的是「鏡頭計算超時、沒附節點」)。

## 逐項核對結果

**宣告成 main 的資料夾,單拿掉一側版面會不會答錯?** 不會,投稿者那句話成立。
- 我在複本裡逐處拿掉引數,先把結構守衛那條斷言關掉,跑 `t_srcset_decl_wiring`。
- 拿掉 `_nodehome_evaluate` 舊側的 `_nodehome_required`:紅,是「推送前:刪掉宣告成測試的檔」那條。
- 拿掉 `_nodehome_route_tests` 舊側、新側:各自紅,分別是「被刪的」與「新加的」兩條提交前情境。
- 只拿掉 `_nodehome_staged_route_tests` 裡舊側或新側的 `_nodehome_layout`:13 條全綠。兩側同時拿掉:紅(提交前被刪、新加兩條)。
- 單側不會答錯的原因:`possible` 用 `any(...)` 取任一側。宣告成 test 時,有帶宣告的那一側為真。宣告成 main 時,漏掉宣告的一側只會多收進候選。之後 `_nodehome_route_tests` 會再用宣告把它濾掉。我想不出能讓單側漏傳答錯的輸入。
- `_pitfall_diff_collect` 三處 `_scan_test_path`:
  - 增行統計(第三處)與逐棧改動行(第二處)各自紅。
  - 第一處(`for f in added:` 那圈棧別題)在 wiring 裡綠,但 `t_srcset_decl_cli` 會紅(「風險掃描、主線有宣告 → 沒有棧別題」),所以整體抓得到。
- `_kt_situation_segments` 交給 `_kt_sit_cache_key` 的那處:紅,是快取那條。

**放行名單那一筆成立。** `_nodehome_required` 在 `include_tests=True` 時,版面只出現在 `not include_tests and _nodehome_is_test(...)` 的短路裡,宣告不影響結果。

**新測試本身。**
- `m._srcset_decl_at` 有 `finally` 還原。情境專案都進 `roots`,由 `_ck_cleanup` 清掉。
- 快取鍵含宣告,所以不會讀到另一份宣告算出的舊結果。快取檔寫在 `~/.cache/lumos/kt-situation`(全域)。測試靠快取鍵含提交編號而不會讀到別次執行的檔。
- 新增的模組層名字都是單處定義(各 2 到 4 次出現,全是新測試自己用)。修補只新增行,沒有刪改既有行。

**說明文字對程式。** 以下我都實際呼叫函式或讀程式驗過,對得上:
- 那一版設定檔讀不懂時:原文提到 `source_sets` 才印警告,沒提到就不出聲。
- 選擇點那一圈含 `Test` 結尾、`test` 開頭、`sharedTest`、名字規則認的測試名。`main` 的項碰到 `test`、`androidTest` 開頭那幾種會跳過。
- 「不讀宣告的」那幾處(`_scan_diff_for_irreversible_hints`、`_lens_changed_lines`、`_choice_test_blobs`、`_is_code_file`)確實不帶宣告。
- 無法驗證:計劃〈實作紀錄〉的「17 種改壞法、8 種原本照綠」。原本那一版的測試我沒重跑。能對上的部分是八處現在都紅,其中兩側版面兩處只有結構守衛會紅。

**整份差異掃一遍。** 讀哪一版、`_srcset_declared` 的比對、三支判斷這幾處沒找到錯。
- 我造了十幾種怪 `dir`(大括號、`!`、`#`、空白、NFD/NFC、尾斜線、`$ ( ) + ^`),比對結果都正確。
- 重複的鍵取最後一個,與 JSON 語意一致。

## 發現

### F1
severity: minor
blocking: 否。沒有任何具體錯誤的輸入讓整體測試全綠,只是守衛的名單與寫法有縫,文件與測試強度的落差。

`scripts/test_lumos.py` 的 `_srcd_calls_missing_decl` 與 `_SRCD_CARRIERS` 有幾個盲點,我在複本裡實跑確認:
- **名單漏列 `_nodehome_mark_note_content`。** 它的參數叫 `route_srcset_decl`,是簽名裡含 srcset 的函式中唯一不在名單的(`_srcset_declared` 是葉端消費者,不算)。把 `_nodehome_evaluate` 裡呼叫它時的 `route_srcset_decl=srcset_decl` 拿掉,結構守衛不會點名,`t_srcset_decl_wiring` 全綠。只有既有的 `t_srcset_decl_cli` 會紅(「提交前與推送前的結論相同」)。
- **守衛的其他看不到處。** 我用小程式碼實跑過:
  - 屬性呼叫 `m._scan_test_path(a)`、別名 `g = _scan_test_path; g(a)`、手上的宣告變數改叫別的名字(例如 `decl`)、模組層呼叫:都不會被點名。
  - 位置錯放(`_kt_sit_path_ok(a, srcset_decl)` 把宣告塞進 `skip`、`_scan_test_path(srcset_decl)`)會被放行。
  - 反過來的誤報:`srcset_decl or ()`、先指派給別的變數再傳、`*srcset_decl`、`_read(srcset_decl)` 都會被誤點名。
  - 目前 `scripts/lumos` 裡的真實呼叫都是 Name 呼叫、位置正確,所以現在沒有實際漏洞。

引句:「_SRCD_NO_PASS_OK = frozenset({("_nodehome_route_tests", "_nodehome_required")})」
引句:「if not (isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id in _SRCD_CARRIERS):」
引句:「layouts = (_nodehome_layout(B.all_paths, srcset_decl), _nodehome_layout(all_paths, srcset_decl))」

file: `scripts/lumos:61363` `_nodehome_mark_note_content` 簽名帶 `route_srcset_decl`,呼叫點在 `scripts/lumos:62004`,這一支不在 `_SRCD_CARRIERS`。
file: `scripts/lumos:61301` 兩側 `_nodehome_layout` 都帶同一份宣告,單側拿掉結論不變,與投稿者說法一致。

最嚴重等級:minor;blocking 共 0 條。
