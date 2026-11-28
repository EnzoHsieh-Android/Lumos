severity: major

## A1 設定讀法寫成「照 `_trusted_decl_ref`」,但實際讀的版本、無起點時的退法、壞值檢查都和既有那套不同,等於多出第二套
severity: major
blocking: 是——專案設定被拿來決定「哪些行不挑選擇點」,讀錯版本就等於讓被審分支自己排除自己,屬於推送閘會漏挑。
引句:「讀範圍起點那一版的設定(照 `_trusted_decl_ref` 的做法,被審分支不能改自己的設定來排除自己的選擇點;沒有起點時讀工作目錄)」

最像的既有做法是目標架構的宣告。流程是 `_trusted_decl_ref`(`scripts/lumos:66209`)取版本,`_arch_targets_at`(`scripts/lumos:66219`)讀那一版,`_lumos_config_at_ref`(`scripts/lumos:66159`)回傳 ok/missing/unreadable/git-failed 四態,路徑樣式檢查用 `_config_glob_error`(`scripts/lumos:66123`)。

1. 讀的版本不一致。`_trusted_decl_ref` 回的是起點與主線的分叉點,不是範圍起點。`_lens_trusted_ref`(`scripts/lumos:66186`)的 docstring 明寫「修補輪的增量範圍、推分支時的遠端分支頂端都不在主線上,退到分叉點」。
   - 照計劃字面「讀範圍起點那一版」實作:分支第一次推送的提交帶了 `choice.skip_dirs`,第二次增量推送(起點是遠端分支頂端)就會讀到這份設定。
   - 預期:設定要讀主線可信版本。實際:被審分支自己排除自己的選擇點,而計劃的目的正是擋這件事。
2. 「沒有起點時讀工作目錄」是第二種退法。既有做法是 `no-base`(新分支首推、起點是空樹)回 `None`,當成沒宣告。`_trusted_decl_ref` 在 no-base 會回 `(None, None)`。
   - 照計劃做:新分支首推讀工作目錄,正好是被審者自己寫的設定。
   - 目標架構那邊的測試分三種情況,這裡的 S1 都沒覆蓋:新分支首推、無主線、分叉點算不出。
3. 壞值檢查和讀不到的處理自成一套。
   - `_config_glob_error` 與 `_arch_targets_config`(`scripts/lumos:66129`)已有「整份不用、附固定原因、不回填專案寫的值」的做法。計劃另寫 dir 是絕對路徑、含 `..`、why 不到 10 字的檢查,警告也沒說要不要回填值。
   - `git-failed`、`unreadable` 兩態計劃沒提。`_arch_targets_at` 分得很清楚:git 失敗要附說明,不能當成沒宣告。
4. 比對方式也是第二套。專案裡路徑排除是 glob(`_cochange_excluded`,`scripts/lumos:65542`;`node_home.ignore` 與 `arch_targets.path` 都用它),計劃改用「以 `/` 為界的前綴」。

建議:把第 1 到 3 點寫成「用 `_trusted_decl_ref` 取版本、用 `_lumos_config_at_ref` 讀、沿用 `_arch_targets_config` 的回傳形狀(內容, 警告)」。比對方式要嘛沿用 glob,要嘛在計劃裡寫明不用 glob 的理由。

## A2 「只改測試」另寫一套程式檔定義,繞過分級現行用的 `_is_code_file`,邊界和它對不上
severity: major
blocking: 是——同一份改動會被兩套定義判成不同的東西,而且有一個方向是少審。
引句:「`_nodehome_code_kind` 認得是程式的檔非空、而且每一支都是測試檔。不用 `_is_code_file`:它一開頭就把測試檔排除,測試檔永遠進不了它。」

`_pitfall_tier` 現在判「有沒有程式檔」只走 `_is_code_file`(`scripts/lumos:16602`,docstring 稱「每支檔有家同一套定義」)。它帶了排除 glob、`.lumos/config` 的 ignore、shebang 判斷。計劃的新集合只用 `_nodehome_code_kind`(`scripts/lumos:50306`)。這個函式對副檔名不在清單的檔一律回 `'shebang?'`,所以「非空」的範圍遠大於程式檔。

1. 多審的方向。測試檔 `app/src/test/ATest.kt` 加上 `.gitignore` 或 `LICENSE`,`_nodehome_code_kind` 回 `'shebang?'`,也不是測試檔,計劃就判「不是只改測試」。
   - 預期:standard(S4 第一例)。照計劃字面實作會得到 high。
   - 同理,`docs/x.py` 被 `_NODEHOME_EXCLUDE_GLOBS`(`scripts/lumos:50094`)排除,不算程式檔,但在計劃的定義裡算。
2. 少審的方向。計劃拿 `_choice_is_test` 當測試判法,再補一條「路徑不含 `src/main`」。
   - 判法的底層是 `_nodehome_is_test`,它的正規式會把任何路徑段是 `test/`、`tests/`、`testing`、`test-utils` 的檔都判成測試(`scripts/lumos:50285`、`scripts/lumos:78837`)。
   - 輸入:`core/src/commonMain/kotlin/x/test/Foo.kt`、`app/src/release/.../testing/Fixtures.kt`。這兩個路徑沒有 `src/main`,卻是正式程式。
   - 預期:high。照計劃會被判成測試,命中風險型樣時只到 standard。
   - 計劃的 S4 只有 `src/main/java/x/test/Foo.kt` 這一例,KMP 與 flavor 的 source set(commonMain、androidMain、release、debug)都沒測。
3. 同一個判法在兩處各補一條不同的例外。選擇點那邊(`scripts/lumos:78861`)照舊把 `src/main/.../test/Foo.kt` 當測試跳過、不挑選擇點。只有分級這邊補了 `src/main` 例外。

建議:改成「`_is_code_file` 的結果當作程式檔集合,再用一個共用判法分出測試檔」,不要兩邊各補一條例外。至少要把 `commonMain`、`*Main` 這類 source set 納入排除,並補測試。

## A3 `--only` 收多行沒指明沿用既有的解析函式與型態
severity: minor
blocking: 否——只是風格,但有沿用既有做法的好處,所以提一句。
引句:「`choice-kill --only` 改成可重複給(`action="append"`),解析成一組 (檔, 行)」

同一支 `choice-layer --redo`(`scripts/lumos:85777`)已經是 `action="append"`,而且用 `_choice_loc_parse`(`scripts/lumos:79727`)解成 `{(檔, 行)}` 集合再傳下去。計劃沒指名要沿用,實作者可能另寫一套解析。錯誤訊息(`_choice_kill_base`,`scripts/lumos:80082`)與下游的「等於那一個」改成「在集合裡」,也最好跟 `--redo` 的集合型態一致。

## 其他
- 已讀,無 finding:`--only` 與 `--reach-only` 互斥的處理(`_choice_reach_only_clash`,`scripts/lumos:82100`),改成吃集合即可。
- 已讀,無 finding:過濾放在 `_choice_changed` 這一層,和既有「跳過集合只有一個定義」的做法一致,choice-points、choice-kill、推送前、lint-waive 都會經過它。
- 已讀,無 finding:新增頂層 `choice` 設定鍵,和 `node_home`、`arch_targets` 同為頂層鍵,沒有跨層問題。
- 已讀,無 finding:反證一步寫成流程與手冊,不加機制,符合計劃的取捨。

最嚴重:major
blocking 條數:2
