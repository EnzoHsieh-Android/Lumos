severity: minor

### a1 健檢分辨「沒宣告」與「宣告寫錯」要另外讀一次設定檔
severity: minor
blocking: 否
引句:「有設定檔而它回 `None`:設定檔最外層是物件、`platforms` 沒寫或是空的、`test_profile` 也沒寫(或是 null)→ `None`」
問題:`_platform_decl_cfg` 成立與否,已經是專案判「有沒有宣告」的唯一一支。它回 `None` 時把兩種情形混在一起:沒宣告,和宣告寫錯。計劃第 4 步為了分開這兩種,要健檢自己再讀一次設定檔原文,並手寫 `_platform_decl_cfg` 條件的反面(最外層是物件、`platforms` 空、`test_profile` 沒寫或是 null)。這會有兩個問題:
- 同一份設定在同一段健檢裡被讀兩次(`_platform_decl_cfg` 一次、步驟 4 的原文一次,後面 `load_platforms` 還有一次)。專案對這件事有明文慣例:`_unseen_decl` 的說明寫「設定檔只在這裡讀一次(代碼審 r1 通才席:原本三處各讀一次)」。
- 反面條件和 `_platform_decl_cfg` 的條件是兩套手寫判斷。日後 `_platform_decl_cfg` 的條件變了,健檢的反面不會跟著變。
這不是第二種「判有沒有宣告」的做法。計劃仍然拿 `_platform_decl_cfg` 判成立,只拿原文分辨「沒宣告」與「寫錯」。專案裡也沒有現成函式回答這個分辨:`_config_left_blank` 只看骨架欄位是否還空著,`_profile_stack_mismatch` 看副檔名。所以不算會擋的問題,只是漂移風險。
證據:file: `scripts/lumos` 的 `_platform_decl_cfg`(約第 7008 行,回 `None` 時不帶原因)、`_unseen_decl_cfg`、`_lint_stack_advice`(兩處呼叫端都把 `None` 一律當沒宣告)、`_config_left_blank`(約第 44651 行,讀原文但回答的是別的問題)。
建議:把「沒宣告、不是寫錯」的判法寫成一支小函式,放在 `_platform_decl_cfg` 旁邊,讓它的條件和 `_platform_decl_cfg` 並排,改一邊時看得到另一邊。或者在計劃裡註明「這支是 `_platform_decl_cfg` 的反面,兩邊要一起改」。

審過其餘修補,沒有發現引入第二種做法或跨層直呼:
- 例外種類:步驟 3 接的 `ValueError`、`OSError`、`TypeError`、`RecursionError`,和 `_platform_declares`、`_lint_stack_advice` 逐字同一組。
- 「表有錯」那一行:`_module_cmds_error_why(pdata, plat, cache)` 的參數與另三個呼叫端一致。三個呼叫端分別是殺傷力驗證(約第 35037 行)、人裁(約第 94987 行)、選擇點(約第 98421 行)。把整個 `pdata` 傳進去、`cache` 給空字典,也符合它的用法。這個函式不含尾巴,健檢可以在呼叫端自己接。
- 單元測試資料夾的判法:疊在 `_srcset_name_kind` 與 `_SRCSET_SURE_TEST_NAME_RE` 上,不另寫正規式。守衛測試 `t_srcset_single_source` 的 `_srcset_pat_users` 只抓 `_PITFALL_DIFF_TEST_PAT` 這一個名字的讀取,另有「正規式逐字不變」那一條。`_SRCSET_SURE_TEST_NAME_RE` 本來就被 `_srcset_sure_test`、`_choice_cov` 等處直接用,新函式用它不會被判成第二份名單。`startswith("testFixtures")` 不在守衛抓的範圍,而且這個排除是必要的,因為 `testFixtures` 能符合 `test` 接大寫開頭的那個形狀。專案裡沒有另一支現成的「有單元測試資料夾」函式。
- b 維持字串前綴:計劃給的理由成立。`_detekt_walk_segments` 會把 `cd android && ./gradlew` 拆成兩段,後半段 `./gradlew` 會被 `_is_gradle_head` 認出,而那一段的執行位置已經不是平台根,拿來判會誤報。
- 往下列資料夾的 `_gradle_layout_fs`:`_android_build_texts(nested_roots=True)` 也會往下找建置根,但它只回建置檔文字,不回資料夾清單。新增的說明句把兩者分工講清楚了,也共用 `_gradle_has_settings`、`_gradle_has_build`,不算第二套。
- 平台根說明句、截斷那半句、回頭條件行:都沒有和既有寫法不一致。回頭條件行用的是 `REVISIT:[when-symbol:路徑::名稱][by:日期]` 格式,符合 CLAUDE.md 規定。

我沒有跑任何實驗,也沒建過暫存目錄,所以沒有東西要清。

共 1 條,blocking 0 條。
