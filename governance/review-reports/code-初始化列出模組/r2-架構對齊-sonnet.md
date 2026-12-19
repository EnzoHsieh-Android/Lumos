severity: clean

## 問 1:分層與依賴方向

結論:沒有繞過共用入口,依賴方向跟鄰居一致。

- `_gradle_layout_fs` 的「往上找最近建置根」改呼叫 `_gradle_root_of`。
  - 依據:`scripts/lumos:96233`。它內部走 `_gradle_dir_prefixes`(`scripts/lumos:96157`),上限是 `E2E_PATH_DEPTH_MAX = 64`(`scripts/lumos:58476`)。
  - 這支函式的 `max_depth` 預設只有 6,在上限內,所以取代自寫的 `_gradle_nearest_root` 不改行為。
  - 引句:「out["tops"] = [r for r in roots if r == "" or ("" not in roots and _gradle_root_of(inner, r) == "")]」
  - `inner = set(roots) - {""}` 是為了符合 `_gradle_root_of` 的前提(集合不含 git 根,找不到回空字串)。
  - `"" not in roots` 是補它「找不到」與「落在根」都回 `""` 的歧義。
  - 我逐例對過原寫法 `startswith(r + "/")` 的行為,結果相同:前綴不含 rel 自己,根自己是 `""` 時其他根都不算 tops。
- `_init_skeleton_done` 的呼叫端 `_init_config_skeleton` 在 `_write_lf` 之後直接呼叫。
  - 順序是 `_init_skeleton_done(...)` → `_init_cs_warn(...)` → `_init_choice_preview(body)`,跟鄰居同一條線。
  - 它只讀 `scan.layout_of('.')`,沒有繞過別的入口。
- 健檢 `_doctor_android_gradlew_line` 兩邊先 `resolve()` 再算相對路徑。這是既有 `Path.resolve().relative_to` 的用法,沒有另造入口。

## 問 2:命名與錯誤處理

結論:沒有不對齊。

- 命名:
  - `_InitGradleScan` 前綴是底線加大駝峰,跟 `_KillTrees`、`_ReviewBasisCtx`、`_SecevCtx` 同。
  - `_init_skeleton_done` 的 `_init_*` 動作式命名跟 `_init_cs_warn`、`_init_choice_preview` 同。
- 輸出:`_init_skeleton_done` 直接 `print`。
  - 依據:`scripts/lumos:44958`(`_init_cs_warn`)與 `scripts/lumos:45026`(`_init_choice_preview`)都是在函式裡直接印、不回傳行。
  - 引句:「print(f"  ✓ 設定骨架 {cfg_path}(★技術棧是推測的,請開檔確認★——猜錯會讓測試掃描與符號檢查靜默失效)")」
- 錯誤處理:`_platform_decl_unset` 改成 `not cfg.get("test_profile")`,跟 `load_test_profile` 完全同口徑。
  - 依據:`load_test_profile` 內 `name = cfg.get("test_profile") or "csharp-xunit"`,同樣是真假值判斷,空字串、null、0、空清單都算沒設。
  - 引句:「return (plats is None or (isinstance(plats, dict) and not plats)) and not cfg.get("test_profile")」
  - 例外照舊由呼叫端接,沒有新的吞例外寫法。

## 問 3:第二種做法

結論:沒有引入新做法。

- 小類別形狀:`_InitGradleScan` 是 `__init__` 加幾個方法,屬性放 `self`。
  - 引句:「self.layouts, self.probes, self._groot = {}, {}, None」
  - 這跟 `_KillTrees`(`scripts/lumos:32827`,`self.live = {}`)、`_ReviewBasisCtx`(`scripts/lumos:24860`,`self.cache = {}`)同形。
- 屬性 vs 方法:`@property def scanned` 是專案裡第二處 `@property`,另一處在 `scripts/lumos:1011`(惰性快取屬性)。有先例,不算第二種做法。
- 快取寫法:`layout_of` 和 `gradle_root` 用 dict 或 None 哨兵,`android()` 內仍呼叫 `_init_android_probe` 的閉包式探針。依據是 `scripts/lumos:45048`,探針本身沒改,所以沒有新的快取風格。
- 取代的字典加閉包寫法專案裡本來就沒有先例,這是 `_InitGradleScan` 該改掉的地方,現在已改掉。

## 三處對齊判定

1. **小類別:真的對齊。** 形狀同 `_KillTrees`,呼叫端改成 `scan.gradle_root`、`scan.android`、`scan.root_for`。
   - `_init_gradle_subdir_body` 與 `_init_run_cmd` 吃的是可呼叫物件,跟 `_init_run_cmd(tp, android, cs_ambig)` 傳 `android` 的既有寫法一致。
2. **改用 `_gradle_root_of`:真的對齊。** 自寫的 `_gradle_nearest_root` 已刪(修補後全檔 grep 無殘留)。`tops` 與 `groups` 兩處都改用它,行為等價,理由見問 1。
3. **終端行直接印:真的對齊。** `_init_skeleton_done_lines` 已改名並改成直接 `print`,舊名在 `scripts/lumos`、`scripts/test_lumos.py` 都 grep 不到殘留。

沒有發現純結構性的不一致,也沒有需要交編排者的 ⚠。

不對齊共 0 條,其中 major 0 條
