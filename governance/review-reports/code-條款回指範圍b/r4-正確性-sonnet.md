severity: major

## C1 生效日覆寫的「轉回去逐字相同」檢查沒有任何測試守,改壞照綠
severity: major
blocking: 是
file: `scripts/lumos:15361`(`_scope_cover_since`);測試 `scripts/test_lumos.py:154398-154429`(`t_spec_gate_scope_coverage_old_plan_hint` 的 r3 E3 段)
具體失敗場景:
- 程式碼註解說「別的 ISO 寫法都對不上」,靠的是 `fromisoformat(v).isoformat() == v` 這一道。
- Python 3.14 的 `date.fromisoformat` 收 `20261201` 與 `2026-W01-1`。少了這道檢查,兩個值都會被當成生效日採用。
- 之後 `_plan_sources_is_new` 拿它跟 `YYYY-MM-DD` 做字串比大小。`"2026-12-20" >= "20261201"` 與 `>= "2026-W01-1"` 都是 False,所有計劃都被判成舊計劃,範圍覆蓋整個靜默失效。
- 測試只餵三個值:全形 `２０２６-１２-１５` 與 `2026-02-30`,這兩個靠 `ValueError` 就擋掉;另一個是 `2031-02-03`,走覆寫生效的正常路。沒有一個走到 `== v` 這一道。
重現(能當場翻紅):在 clone 把 `.isoformat() == v` 換成 `.isoformat() != ""`,跑 `python3.14 scripts/test_lumos.py -k scope_coverage_old_plan_hint`,結果 `11 passed, 0 failed`。同一個 clone 手動呼叫:`LUMOS_SCOPE_COVER_SINCE=20261201` 回 `20261201`,`2026-W01-1` 回 `2026-W01-1`(預期都該退回 `2026-12-15` 並印「不採用」)。
修法:補 `20261201`、`2026-W01-1` 兩個值,斷言退回預設且 stderr 有「不採用」。
引句:「ok = _dt.date.fromisoformat(v).isoformat() == v」

## C2 `[`scope`]` 這種寫法會被疑似變體掃描誤報
severity: minor
blocking: 否
file: `scripts/lumos:14058`(`_scope_mark_variants` 的拿掉反引號再找那一段)
具體失敗場景:行裡寫 ``[`scope`]`` 或 ``[`noclause:理由`]``(計劃在講解標記寫法,常見),拿掉反引號後變成 `[scope]`,`[` 又看得見,所以印「像範圍回指但寫歪了」⚠。舊版這種寫法不報。只是提醒、不擋,每類上限 5 行。
引句:「if a not in good and a not in out and "`" in line[a:z] and shown(a, a + 1):」

## 逐項驗收(不成 finding 的結論)
- **①四處一致(讀理由、剝除、疑似變體、錯位提醒):**
  - 造了 24 種輸入逐一比對:合格、頭夾反引號、尾夾反引號、理由內夾反引號、沒收尾、包在 `[test:]` 或 `[manual:]` 裡、大小寫、全形方括號與全形冒號、冒號前有空白、`[no`clause:`。
  - 四處由同一支 `_scope_mark_spans` 導出,結論一致。
  - 另外隨機跑 15 萬行,檢查「同一位置同時是合格標記又是疑似變體」,0 筆。
  - 空的 ``` `` ``` 夾在理由尾端(`[noclause:理由…``]`)這種寫法,新版算合格,舊版算變體。這是 shown 判法的自然結果,四處仍然一致,不報。
- **②`_scope_fields` 線性化:** 在 37b9d5cf3 與 d94e4e5d4 兩份 clone 上,對 20 萬個隨機行比 `_scope_marks_read`,差異 0。範圍涵蓋巢狀 `[test:a [audit:b [scope:1]]`、不收尾、`manual` 全形或半形、`[keeps`、空值 `[test:]`。理論上也成立:內層開頭的收尾一定與外層同一個 `]`,新增的區間都是舊區間的子集。
- **③拆函式:**
  - `_scope_items` 對 12 萬份隨機計劃文字(混合 `##` 標題、圍欄、HTML 註解、免條款標記、反引號),新舊輸出完全相同,差異 0。
  - 拿掉 `_scope_pick_section` 的 `k < len(spans)` 等防護後,仍成立。`_h2_section_lines` 的可見行一定落在某一節的區間內(標題行不在可見行裡)。
  - `_choice_scope_hint` 的路一、路二逐行比對,等價。`hits = route1 or route2` 與原本「路一沒結果才跑路二」相同。
  - 把 `or route2` 拿掉,`-k t_choice_points_scope_hint` 有 10 條紅,測試抓得住。
  - `_situation_rule_insert` 改用 `_clause_rows_noindex`,與原本的 `clause_bindings` 加 defined 過濾逐字相同。
- **④`_scope_cover_since`:**
  - 實測 `20261201`、`2026-W01-1`、`2026-1-1`、`2026-12-01T00`、全形、`2026-02-30`、`0000-01-01` 全部退回預設;前後帶空白的 ` 2026-12-01 ` 與合法日期通過。
  - 一個值只講一次,成立。
  - 唯一問題是 C1 的測試缺口。
  - 注意:值裡夾 NUL 時,`os.environ` 自己就拒絕設定,到不了這個函式。
- **變異抽查(各自在獨立 clone 改一處):**
  - 把 `closes[k] + 1` 改成 `closes[k]`:`t_spec_gate_scope_bad_marker` 3 條斷言紅,抓到。
  - 拿掉 noclause 收尾 `]` 必須看得見的檢查:跑 `-k scope` 全子集,`t_spec_gate_scope_noclause` 2 條紅(`579 passed, 2 failed`),抓到。我一開始只跑單一測試名,結果看起來沒抓到,是我的跑法造成的誤判。
- **〈修補配對案例〉逐列:** G1 到 G4 驗收通過;G5 的疑似變體部分通過但有 C2(誤報);G5 的生效日部分有 C1(測試缺口)。標為 preserve 與 doc 的幾列沒有發現。
- **固定席節點:**
  - 鏡頭檔沒算出殘留,也沒附固定席節點,殘留合約那條無從判。我另外對照了清單:這份 diff 沒碰 `search`、guard-kill、`re-inject`、bound-tests、`slim` 這幾組程式路徑。
  - design-loop 處置閘那條 `[SN]` 與 `[綁定測試:有]`,涉及 `clause_bindings`。diff 對它只加讀 `scope`/`scope_bad`,條款綁測試判定沒動;沒寫新標記的行,`_scope_mark_spans` 一開頭就回空,條款指紋照舊。判不影響。
  - 測試假綠形態那條要求還原翻紅釘配前置斷言。C1 是一個還原了也不翻紅的實例,見上。

臨時目錄與 `gctl-run-*` 現場已刪。

最嚴重 severity:major;blocking 共 1 條
