severity: minor

整體判斷:正式碼這邊(`scripts/lumos`)沒有第二種做法,也沒有跨層直呼。唯一不一致在測試輔助函式,屬於 minor。

**問 1 分層與依賴方向:對齊**
- 新常數和兩個建構函式放在原本 `TEST_METHOD_RE` 的位置(`scripts/lumos:6143-6200`)。這是鄰居 `KOTLIN_TEST_RE`、`JAVA_TEST_RE`(`scripts/lumos:6212` 一帶)和 `_JS_TITLE_LIT` 的老位置,也是用常數組字串的老做法。
- 剝註解仍然只走 `_strip_test_comments`(`scripts/lumos:7362`),它再呼叫全庫唯一的 `_strip_c_comments`。`csharp=True` 與 `_cs_strip_spans` 是選擇點那一列既有的(`scripts/lumos:7091`、`7268`、`84598`),新模式只是多接一條,沒有另寫剝字串的掃描。
- 所有讀 `comment_strip` 的地方都經 `_strip_test_comments`(`scripts/lumos:7319`、`7404`、`32771`、`79344`),所以不會漏掉新模式。
- 自設正則的剝法切換放在 `_apply_test_overrides`(`scripts/lumos:6552-6559`)。單平台走 `load_test_profile`(`scripts/lumos:6529`),多平台走 `load_platforms`(`scripts/lumos:6682`),兩條都會經過。
- 推送閘取 `attr_hint` 的路徑是 `plats[plat]["profile"]["attr_hint"]`(`scripts/lumos:79393`),跟 doctor Check T 的 `pdata["platforms"][plat]["profile"]["attr_hint"]`(`scripts/lumos:2499`)同一條。`scripts/lumos:79043` 的註解也寫明 `attr_hint` 本來就是「表裡帶說明、執行期印給使用者」的前例。
- `TEST_METHOD_RE` 維持模組載入時直接 `re.compile`,而且沒有佔有式量詞,符合 `t_lumos_module_level_regex_loads_on_old_python`(`scripts/test_lumos.py:91316`)的規定,跟 Java、Kotlin 那幾條有界量詞的寫法一致。

**問 2 命名與錯誤處理:大致對齊,有一處 minor**
- `_CS_RE_*_MAX` 對應既有的 `_X_MAX` 慣例(`_TEST_NAME_MAX`、`_PQ_ID_MAX`、`_SECEV_*_MAX`)。`_CS_` 前綴在選擇點那一帶也已使用(`_CS_TEST_HELPER_SEGS`)。
- `csharp+strings` 跟同一張表的 `c-style` / `c-style+strings` 同一個命名樣式。選擇點表用的是 `"strip": "csharp"`,那是另一張表。
- `custom_regex_strip` 是單列的選填鍵,放法跟 `file_name_match`、`file_must_match` 這類單列旋鈕相同。
- `t_bound_tests_cs_*` 沿用既有 `t_bound_tests_*` 的取名。docstring 的 `[S#]`、「應抓到的錯」格式、`check("①…")` 也跟鄰居一致。
- `⚠` 兩點交編排者,我不判:
  - 建構函式取名 `_cs_test_attr_pattern` / `_cs_test_method_pattern`。鄰居有兩種:`_kt_trigger_re` 回字串,`_test_name_boundary_re` 回已編譯物件,常數則用 `_PAT`。專案沒有「回傳字串的函式用 `_pattern` 結尾」的先例,但差別很小。
  - 推送閘多印的 `attr_hint` 沒有過 `_kill_esc`,doctor 那邊有(`scripts/lumos:2504`)。`attr_hint` 是內建常數、設定檔改不到,所以安全,只是寫法不一。

F1. 測試輔助函式另起一組,沒有擴充既有的 `_fs_discover`
severity: minor
blocking: 否 — 結構是對的,只是測試輔助函式平行多了一套,不影響正式碼的做法
引句:「root = Path(tempfile.mkdtemp(prefix="gctl-cs3-"))」
佐證:`scripts/test_lumos.py:113178`(`_cs3_repo`、`_cs3_discover`、`_cs3_rm`)。`scripts/test_lumos.py:112614-112626` 已有 `_fs_write` 和 `_fs_discover(profile, files)`,做的是同一件事:建暫存 repo、寫檔、`discover_test_methods`。新版多了「讀設定覆蓋」和「收尾刪暫存」兩點,是有理由的。但前綴 `_cs3_` 另開一家,而 `_cs_*` 已被選擇點測試占用(`scripts/test_lumos.py:163263` 起),以後找輔助函式的人要猜。建議讓 `_fs_discover` 收選填的設定,或在 docstring 寫明為什麼不擴充它。

**問 3 第二種做法:正式碼沒有,測試量法有兩點判不準,不報**
- 組正則:常數加 `%d` 組字串,跟 `_JS_TITLE_LIT`、`_RAN_EVIDENCE_PREFIX` 的老做法一樣,不是新機制。
- 剝字串:重用 `_strip_c_comments(csharp=True)`,沒有第二套。
- 效能量法有三種並存,新增的都沒有超出現有範圍:
  - 絕對秒數:`t_js_comment_strip_linear`(`scripts/test_lumos.py:112663`)。
  - 4 倍放大比耗時:`scripts/test_lumos.py:165844` 已有「4 倍耗時不到 9 倍」。
  - `process_time` 取最小值:`scripts/test_lumos.py:128217` 已有。
  - 新的 `_cs3_cpu`(`scripts/test_lumos.py:113394`)是這幾種的組合,只是沒關垃圾回收、取三次而不是五次,屬風格差。
- ⚠ 記憶體量法:新測試用 `tracemalloc` 量正則(`scripts/test_lumos.py:113483`)。同一支檔裡 `scripts/test_lumos.py:113535` 附近的 `t_comment_strip_big_string_memory` 有一句註解說「正規式引擎的狀態堆疊 tracemalloc 看不到」,所以改用子程序加 `ru_maxrss`。我在 Python 3.14.6 實測,對一個 300 萬字元的字串跑舊式 `(?:[^"\\\n]|\\.)*`:`tracemalloc` 峰值約 373MB,`ru_maxrss` 增量約 359MB,兩者吻合。所以鄰居那句註解在 3.14 下不成立,新測試用 `tracemalloc` 可行。這是鄰居註解過時,不是這份 diff 的錯,建議編排者另記一筆。

固定席(8 篇)逐組判斷,結論都是不破壞:
- **bound-tests-gate**:`★INVARIANT★` 要求懸空、偽證據、名字不合法、證不出跑過就擋。這份 diff 只在偽證據的紅色說明後多接一句,判定與擋下行為不變。
- **bound-tests-gate 的跑過證據**:`csharp-xunit` 的跑過證據機制沒有動。
- **guard-kill**:`★INVARIANT★` 講的是 rc 優先序和 JSON 純度,不碰。SkippableFact 相關的 PITFALL 管的是結果檔解析,存在性檢查多認屬性名不影響。
- **測試假綠形態**:`★INVARIANT★` 要求修 bug 的翻紅釘配前置斷言。新測試的 `①`~`⑰` 有前置判斷(例如「綁定狀態都是 real」、`check("⑤…認得 Mem1")` 同時判認得),符合。
- **規格閘**:`_spec_gate_push_one` 判存在的路徑沒改。新測試 `⑰` 還用 `_cs3_spec_gate_push` 明確驗了這條,所以不破壞。
- **test-profile-multiplatform**:Java 有界量詞的 KEY 規則(無界中段是洞)被 C# 新正則照辦,有界、互斥分支、有測試釘常數。多平台覆蓋走 `_apply_test_overrides` 兩條路徑都有處理。
- **check-t-sentinel**、**lumos-cli-read**、**pitfalls-code-loop**:`★COMBO★` / 搜尋過濾 / 放行早退這幾條合約都不碰這次改的碼路徑。這份 diff 只改存在性正則和剝法,不動 doctor 的判定骨架。

不對齊共 1 條,其中 major 0 條
