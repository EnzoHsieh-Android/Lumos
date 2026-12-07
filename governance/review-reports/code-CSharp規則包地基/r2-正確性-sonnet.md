severity: minor

**整體結論(白話):** 修補照作者的說法生效了。ancestors 叫 bin/obj 的絕對路徑,規則現在照樣會報。我沒找到會做出錯行為的缺口,只有一處小漏洞(c1)。

## c1 讀檔權限錯誤沒接,仍噴 traceback

severity: minor
blocking: 否
引句:「    except UnicodeDecodeError as e:」
file: `configs/ast-grep/kotlin-android/check.py:2453`(在修後現檔的 `_alert_read`;這個行號是依 patch 位置推的,我沒在修後現檔核對)

`_alert_read` 的說明寫「明給卻不在、不是 UTF-8 都算問題」,但它只接 `UnicodeDecodeError`。檔案存在但沒有讀取權限(`OSError`/`PermissionError`)時,`--catalog` 和 `--skill` 都會直接噴 Python traceback。

- 我對 `--skill` 實跑過:對技能文件 `chmod 000` 後出現 `PermissionError: [Errno 13] Permission denied`。離開碼靠例外剛好是 1,所以閘不會漏放。
- 這個行為修前也一樣,不是回歸。
- 單人自用工具很少遇到,所以只標 minor。

歸因:未判定(修前讀檔同樣沒接;修補聲稱處理讀檔問題但只處理一半)。查證:`chmod 000 skills/csharp-idioms/SKILL.md` 後跑 `--alert-pack ... --skill skills/csharp-idioms/SKILL.md`,出現 `PermissionError` traceback、rc=1。

## 已驗主張(都是實跑)

測試都在複製出來的臨時副本上做,沒動 repo。

1. **祖先目錄叫 bin/obj**:專案放在 `.../bin/obj/proj/` 底下,用接閘設定、絕對路徑掃。`Foo.cs` 的空 catch 照樣命中。
2. **產生碼檔名**:
   - 被略過的有:`Foo.g.cs`、`Foo.g.i.cs`、`Foo.generated.cs`、`Foo.designer.cs`、`Foo.Designer.cs`、`*.AssemblyInfo.cs`、`*.AssemblyAttributes.cs`、`TemporaryGeneratedFile_*`(含放在子目錄、以及相對路徑 `../` 的呼叫方式)。
   - 沒被誤略過的有:`a.g.b.cs`、`g.cs`、`MyTemporaryGeneratedFile_x.cs`。
   - `Foo.g.cs.bak` 副檔名不是 `.cs`,ast-grep 本來就不掃。
   - 大小寫變體 `.DESIGNER.cs`、`.Generated.cs`、`.G.cs` 照報,和文件寫的「大小寫要一樣」一致。
   - 這台 macOS 是大小寫不分的檔案系統,所以我把大小寫變體放在獨立目錄測。
3. **有無 .gitignore**:
   - 讀了 `_lint_wt_pairs`。它走 `_lint_wt_changed`,被忽略的檔不列入。`_stack_changed_ok` 沒有 obj/bin 的名字過濾。
   - 專案有 .gitignore 時,obj/bin 不會被送掃。
   - 專案沒有 .gitignore 時,obj 底下檔名不像產生碼的檔(例如 `Microsoft.NET.Test.Sdk.Program.cs`)會被掃到,而且會吃掉那 50 支的上限。
   - 這點技能文件〈回合結束檢查〉的先決條件寫清楚了,圖譜和型錄的說法也一致。
4. **型錄表(`section_table`)**:
   - `section_table` 本體只改了 docstring。
   - 紅燈:欄位順序對調、表頭多一欄、同代號但規則不同的重複列、級別寫錯字(「停防」)、整張表被清空、節名不見、缺「級別」欄、規則 id 空白、出處空白,全都 rc1 且訊息正確。
   - 規則 id 少了反引號仍通過,這是設計容許。
   - 兩列完全一樣的重複列也通過(同代號、同規則、同級別),沒有具體危害,所以我沒標成 finding。
5. **離開碼**:
   - 只給 `--catalog`、或只給 `--catalog-section`:rc2(參數錯)。
   - 兩個都不給:rc0(不比型錄)。
   - 型錄節不存在:rc1。
   - `--skill` 或 `--catalog` 給目錄:rc1,訊息是「不在」,說法略不精確但不影響判定。
   - 檔不存在、非 UTF-8:rc1。
   - `--json` 輸出的 `compared` 都是 false。
6. **`_sample_owner(root=)`**:
   - 不給 root 時 Kotlin 行為不變(絕對與相對路徑兩個呼叫都對)。
   - 給絕對 root、相對 f(相對於 HERE)、相對 root、帶 `..` 的 root,歸屬都算對。
   - f 在 root 外回 `''`。
   - 我沒測到符號連結的 root:我的符號連結實驗寫壞了,回了 None,不算數。
7. **交易規則**(實跑在 `sgconfig-unwired.yml`):
   - 有命中:`static async` lambda、`async static` lambda、`async delegate`(含括號)、`static async delegate`、`async x =>`、async 方法裡的同步 lambda、async 方法裡的同步 delegate(註解承認的已知誤報)、async 區域函式。
   - 沒命中:同步 `delegate`、同步 `static () =>`、同步區域函式裡只有 async lambda 但 Suppress 在外面。
   - 這些和規則註解、型錄描述一致。
8. **`skill_problems` 新增的「每條規則都要有標註」**:拿掉反引號、改成錯代號、全形括號各跑一次,結果都符合預期。
9. **既有測試**:`python3.14 scripts/test_lumos.py -k csharp_rulepack` 結果 185 passed、0 failed。

## 未驗範圍

- 沒跑 Kotlin 整套或 `--choice-pack` 的修前修後輸出逐字比對,作者的「逐字相同」我沒獨立驗證。
- 沒驗 300 條規則假包 39 秒的效能數字。
- 沒做「90 處改壞」的變異,也沒逐支審 `r2-repair-T.patch`。
- 圖譜鏡頭裡的殘留與問答合約(`governance/residual-index.json` 等)我沒查,所以第 67 行「殘留逐條必答」那題我沒有答。
- 符號連結的 root 歸屬沒驗到,見上面第 6 項。

臨時目錄已用字面路徑刪除,repo 沒動。
