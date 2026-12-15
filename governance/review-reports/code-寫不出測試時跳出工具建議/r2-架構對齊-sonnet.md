severity: major

整體判斷:讀檔改走 `_nodehome_cat_blobs_capped` 和建議表載入改走 `_note_template_fill` 都對齊了。只有一處不對齊:建置檔去註解另寫了一套,而專案已有現成的。

## 問 1:分層與依賴方向

對齊。
- `_test_tools_blobs` 現在呼叫既有批次讀取 `_nodehome_cat_blobs_capped`,不再自己開 `git cat-file`。這個函式的 docstring 明講「上限放在批次讀取這一層,不另起查法」。
  - file: `scripts/lumos:57045`
  - 單支上限與總量上限直接用它的 `max_bytes`、`max_total_bytes`。
  - `deadline=time.monotonic() + 30` 的寫法跟 `scripts/lumos:77492` 一致。
- `_test_tools_names` 仍用 `_lens_git`,`-z` 輸出不需要 `quotePath`。
  - file: `scripts/lumos:81639`
- `_test_tools_load` 走 `_note_template_fill`,跟 `_note_audit_prompt` 同一個載入入口。
  - file: `scripts/lumos:66379`
  - 它把根鎖在工具安裝樹,不讓被分析專案的同名檔蓋過。這跟鄰居「專案優先」不同,但 docstring 講了理由,屬刻意的涵蓋面差異,不列。

## 問 2:命名與錯誤處理

對齊。
- 環境變數 `LUMOS_TEST_TOOLS_HINT` 判法是 `== "0"`,是專案既有的恰為 "0" 判法。
- 錯誤與回傳碼沒變(讀不了表回 2、吞所有例外)。
- 資料檔的 `install` 鍵(跟 `have` 擇一)沿用既有的 `鍵: 值` 與檔頭寫法。
- 新測試 `t_test_tools_project_scan`、`t_test_tools_read_limits` 用 `check(...)`、臨時 repo 加 `shutil.rmtree`。替換模組函式後在 `finally` 還原,跟 `t_test_tools_situation_rule_hint` 的 `m.cmd_guard_kill = real_kill` 同一種夾具寫法。

## 問 3:第二種做法

### F1
severity: major
blocking: 是
引句:「kept = [ln for ln in _TEST_TOOLS_XML_COMMENT_RE.sub("", text).split("\n") if not ln.lstrip().startswith(("//", "#"))]」
file: `scripts/lumos:45177`(既有 `_kt_strip_comments`),`scripts/lumos:45174`(既有 `_XML_COMMENT_RE`),`scripts/lumos:46540`(`_android_build_texts` 的用法)

- 既有做法:建置檔去註解已有現成入口。
  - `_kt_strip_comments(txt, xml=...)` 的 docstring 寫「建置檔剝掉註解再比對(註解裡提到 org.springframework.boot 不算宣告)」。
  - Gradle 走全庫唯一的 `_strip_c_comments`(`scripts/lumos:7489`,docstring 寫「全庫只有這一個入口」)。
  - XML 走 `_XML_COMMENT_RE`。
  - TOML 版本目錄檔,`_android_build_texts` 另外用 `_ci_strip_comment` 處理 `#`。
  - 那個函式同樣是讀「Gradle、libs.versions.toml」並剝註解後比對相依,跟這次要做的事完全一樣。
- 這次差在哪:新寫了 `_TEST_TOOLS_XML_COMMENT_RE`(跟 `_XML_COMMENT_RE` 同樣是 `<!-- -->` 規則,但少了「沒閉合到檔尾」的處理),再加一個「行首是 `//` 或 `#`」的逐行判斷。
- 新寫的為什麼不能直接用既有的:找不到涵蓋面理由。
  - 既有的涵蓋是新的超集:Gradle 的區塊註解和行尾註解都會剝。
  - 新寫的 docstring 自己承認「行尾註解、/* */ 區塊不處理」。
  - `.csproj`、`.toml` 的副檔名分流,`_android_build_texts` 已有現成寫法可抄。
  - 這是修補自己造成的第二套寫法,不是原有的。
- 歸因:有證據的修復回歸(修補引入的第二種做法)。
  - 修前版本(d9830836)沒有任何去註解,所以不是修前就有。
  - 兩版查證:用 Python 3.14 載入修後的 `scripts/lumos`,同一批輸入分別丟給新舊兩套,各印是否還含相依字樣。

  | 輸入 | 新寫 `_test_tools_build_clean` | 既有 `_kt_strip_comments` | 修前 |
  |---|---|---|---|
  | `/* testImplementation("org.robolectric:robolectric:4.18.1") */` | 仍判「已經有」 | 去掉 | 判「已經有」 |
  | `dependencies {} // testImplementation("org.robolectric:robolectric")` | 仍判「已經有」 | 去掉 | 判「已經有」 |
  | 整行 `// testImplementation(...)` | 去掉 | 去掉 | 判「已經有」 |
  | `<!-- <PackageReference Include="Testcontainers.MsSql" /> -->` | 去掉 | 去掉 | 判「已經有」 |

  修前版本我沒有另外載入執行,這欄是從修前程式沒有去註解推出來的,不是實跑。
  - 同一個案例,既有函式能正確判成「不算已經有」,新寫的判不到。
  - 後果:建議被少印。

### ⚠ 交編排者(鄰居本身不一致,不硬判)
- `_test_tools_rel_ok` 自己寫了 `".." not in rel.split("/")` 加換行與 NUL 的檢查。專案裡的 `..` 路徑檢查是各處自己寫的(`scripts/lumos:28945`、`scripts/lumos:25195`、`scripts/lumos:44221`),沒有共用函式可重用。
- 這支還多擋了換行與 NUL,是批次輸入特有的限制,不算第二種做法。
- `_test_tools_blobs` 沒帶 `pre=_git_untrusted_c()`。碰不信任 repo 的鄰居(`scripts/lumos:47602`、`scripts/lumos:80808`)有帶,但 `scripts/lumos:10714`、`scripts/lumos:45479` 也沒帶。修前的 `_lens_git` 版本同樣沒帶,所以不是修補造成。

## 已驗與未驗

- 已驗:
  - F1 的四種輸入實跑,結果如上表。
  - `_note_template_fill`、`_nodehome_cat_blobs_capped`、`_nodehome_cat_sizes` 的原始碼我讀過,確認行為與修補差異宣稱一致。
  - 修補差異全文讀過。
- 未驗:
  - 沒有另外載入修前版本跑,所以上表「修前」欄是推論。
  - 沒有跑 `-k test_tools` 子集。
  - 沒有量記憶體或效能。
  - `_test_tools_blocks` 另有一套塊頭解析(`===` 塊頭加 `鍵: 值`),與 `_arch_tpl_blocks`(`scripts/lumos:76032`)的塊內文格式不同。塊頭慣例相似但本體文法不同,我判為合理的涵蓋面差異,沒列 finding。

**三問答覆:**
1. 修復效果:讀檔上限與批次讀取的行為證據來自既有函式的原始碼。去註解的修復效果只部分成立,F1 的兩種輸入仍漏。
2. 相鄰路徑:choice-kill 與 situation-rule 的回傳碼、吞例外、`LUMOS_TEST_TOOLS_HINT=0` 的路徑,在差異中沒有被動到。
3. 同案例前後:見 F1 的表。

不對齊共 1 條,其中 major 1 條
