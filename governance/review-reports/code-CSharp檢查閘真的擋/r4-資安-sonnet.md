severity: major

# 資安席 r4 報告(code-CSharp檢查閘真的擋)

**白話結論**:r4 修補確實補上 r3 的洞。方案裡有專案在編譯前失敗、別的專案有報告時,不再被判乾淨。我另外找到一個「建置明明失敗、閘只說沒檢查到就放行」的角落(s1,原有漏查,不是這次修補造成的),還有兩個縱深類小問題。所有實驗都在臨時目錄用真 dotnet 9.0.117 跑。我沒有改 `/Users/enzo/harness/lumos-csharp-port` 裡的任何檔。臨時目錄已刪。

## s1 改到的檔有「建置前步驟報錯」時,錯誤被丟掉,只回「沒檢查到」(rc3)而放行
severity: major
blocking: 是
引句:「    return {"rule": rule, "file": path, "rel": rel, "line": int(org.group("line") or 0), "message": tail.group("text")}」
file: `scripts/lumos:47849`(`_lint_project_collect` 用 `skip` 把落在沒被涵蓋的改到檔上的結果全丟掉);`scripts/lumos:47835`(`_lint_project_uncovered`)

攻擊路徑:
- 誰:使用者本人,或照常操作的 AI。
- 從哪:改一支 `.cs`,同一個專案裡有建置前的自訂步驟(`BeforeTargets="CoreCompile"`),它回報「錯誤位置就是這支 .cs」。例子是 `<Error File=".../b.cs" Text=…/>`,或會寫出標準錯誤格式的檢查或產生器工具。
- 送什麼:一次正常的 `git push`。
- 拿到什麼:建置失敗,但閘走 `uncovered`,狀態 `not-checked`、rc3。推送前掛鉤只有 `blocked` 才擋,所以放行。錯誤本身沒有列給人看。

失敗場景(已跑):
- 專案 B 的 `B.csproj` 裡有一個編譯前目標 `<Error Code="GEN001" File="$(MSBuildProjectDirectory)/b.cs" Text="generator rejected this file"/>`,並改動 `B/b.cs`。
- `dotnet-sarif` 的紀錄檔和合成報告確實有這一條:`B/b.cs : error GEN001: generator rejected this file`。
- B 沒編到,所以 `b.cs` 不在涵蓋清單裡,被列為 uncovered。
- 位置落在 `skip` 內的合成錯誤被丟掉,沒有進連帶錯誤的比對。

重現:
```
lumos lint-new --diff main..t4 --repo <repo>   # t4 = 上述 B.csproj 加 b.cs 的註解改動
修補前版本(7c46de2): 沒檢查到:1 支改到的檔沒有被報告涵蓋(狀態 not-checked)  rc=3
修補後版本(de7bdb3): 同上  rc=3
```
- 對照:同一個錯誤若落在 `.csproj`(例如 Exec 失敗的 MSB3073),會正確擋下(rc1)。
- 這跟計劃的統一規則「現在那一版的 error 一律進比對,不看涵蓋清單列了沒」,以及 csharp-idioms 手冊那句「編譯錯誤不分落在哪支檔都擋」衝突。
- 建議:level 為 error 的結果即使在 `skip` 內,也要進連帶錯誤的比對。

歸因:**有證據的原有漏查**。修補前後都是 rc3,修補前讀不到建置紀錄所以更看不見。

## s2 兩邊同一個建置錯誤,訊息帶隨機或暫存內容時被當成新增,而且放行也留不住
severity: minor
blocking: 否
引句:「        return {"rule": rule, "file": None, "rel": None, "line": 0, "message": head + tail.group("text")}」
file: `scripts/lumos:46448`(`_lint_sarif_text` 只去掉取出樹的路徑字首)

攻擊路徑(誤擋方向):
- 誰:使用者。
- 從哪:改動前就建置失敗的專案(舊債),改了一行 `.cs` 再推。
- 送什麼:該建置錯誤訊息帶每次不同的字串,例如暫存檔名、GUID、時間。
- 拿到什麼:每次推都被擋。放行指紋(規則、檔、訊息的雜湊)也跟著變,`lint-waive` 下次又失效。

重現:base 的 `B.csproj` 有 Exec,它印 `gen.sh : error GEN9: cannot write /tmp/gen-$([System.Guid]::NewGuid())` 並 `exit 1`。head 只改 `A/a.cs`。
- 修補前:clean,rc0。這是因為它根本看不到建置錯誤,屬於盲。
- 修補後:`blocked`,2 條新增(GEN9 和 MSB3073,訊息都含不同的 GUID)。

歸因:**有證據的修復回歸**(修補後才會誤擋)。條件很窄,要改動前就建置失敗而且訊息帶隨機內容,而且「寧可多擋」是計劃寫明的取捨。所以標 minor。

## s3 用 PATH 缺 dotnet 的環境(例如圖形介面的 git 用戶端)推送,有明確編譯錯誤也放行
severity: minor
blocking: 否
引句:「        print("擋下:找不到 dotnet 執行檔——不產出報告,免得一條沒跑的檢查被當成乾淨。", file=sys.stderr)」
file: `scripts/lumos:70570`(`cmd_dotnet_sarif`);環境類自動放行在 `scripts/lumos:47811`(`_lint_new_classify`)

攻擊路徑:
- 誰:使用者。
- 從哪:macOS 上從 Rider、Fork 這類圖形介面推送。這類環境的 PATH 常只有 `/usr/bin:/bin`。
- 送什麼:帶 `int x = "s";` 這種編譯錯誤的提交。
- 拿到什麼:`env-unavailable`、rc3,放行,只留「提醒」。

重現:`env PATH=/usr/bin:/bin lumos lint-new --diff main..t0` 輸出「沒檢查到:…找不到 dotnet 執行檔」,rc3。同一個提交在正常 PATH 下 rc1 擋下。

這是既有的環境類設計(跟檔案命令工具沒裝同一待遇),不是 r4 新增,所以標 minor。

歸因:有證據的原有行為。

## s4 報告資料夾路徑含 `=` 時,建置紀錄檔靜默不產生
severity: minor
blocking: 否
引句:「_DOTNET_SARIF_BAD_CHARS = (",", ";", "%")」
file: `scripts/lumos:70571`

這條是推論,不是已重現的攻擊。

- 我實跑 `--out-dir …/o=eq`:rc0,資料夾裡沒有 `lumos-build-errors.log`,也沒有任何錯誤訊息。
- 後果:這次的建置前步驟錯誤沒有被讀進合成報告。若編譯器報告裡剛好已有 error(keys 非空),通用的 `LUMOS-BUILD-FAILED` 補丁也不補,這種情況只剩編譯器報告能擋。
- 閘自己的暫存位置在 `tempfile.gettempdir()` 底下。所以只有 TMPDIR 帶 `=` 才會中,機率低。
- 建議:把 `=` 也加進 `_DOTNET_SARIF_BAD_CHARS`(逗號、分號、百分號已經在擋),或在 `--out-dir` 的路徑含 `=` 時回「擋下:」。

歸因:未判定(沒跑修補前版本的 `=` 路徑,只確認修補後的行為)。

## 三問與正向主張的證據
所有案例在 `/tmp/lumos-seat-work/.../r1` 的小 git repo(App.sln,專案 A 和 B,宣告 `{LUMOS} dotnet-sarif --project App.sln --out-dir {LINT_SARIF_DIR}`)用 `lint-new --diff` 跑。before 是 7c46de2 的 `scripts/lumos`,after 是 de7bdb3。repo 已隨臨時目錄刪除。

**問一,原問題的修復效果有何行為證據**:有。
- claim:方案裡一個專案在編譯前失敗、別的專案有報告時,不再判乾淨。
- input:t1。B.csproj 有 `<Target BeforeTargets="CoreCompile"><Error Text="prebuild failed…"/>`,另改 `A/a.cs`。
- expected:擋下並列出 B 的建置錯誤。
- case_source:本席自造,真 dotnet。
- before:只看到 A 的一條 CS0169,B 的失敗完全看不到。
- after:2 條新增,多出 `B/B.csproj:2 [MSBUILD] prebuild failed…`。
- comparison:after 抓到 before 抓不到的。
- attribution:修復。

**問二,正常、錯誤與相鄰呼叫路徑是否仍成立**:大致成立,例外是 s1、s2。
- 正常編譯錯誤:t0,`int x = "s"`,after 擋 1 條 CS0029,紀錄檔那條沒有重複合成。
- 改動前就有的同一個建置錯誤(訊息固定):t7,改動前 B 編譯前失敗、head 只改 A。after clean,不誤擋。
- TreatWarningsAsErrors 改動前就違規、head 只改別行:t2..t2b,clean。
- 多目標框架:t9,`net9.0;netstandard2.0`。after 擋下 2 條 CS0029。這兩條是兩個框架各一份報告,也是修補前就有的數量。紀錄檔那邊沒有多合成。
- 離開碼不是 0、沒有紀錄檔:`--project Nope.csproj`。after 補出 `LUMOS-BUILD-FAILED`,離開碼 2,並附空的涵蓋清單。
- NuGet 還原失敗(不存在的套件):after 擋下 `B.csproj:0 [NU1101]`,並把 `b.cs` 列為沒檢查。
- 只改專案檔不跑建置:這是計劃寫明的已知行為,我沒有另外驗。

**問三,新發現的同一案例在修前、修後各是什麼結果**:
- s1:兩版都是 rc3(同一案例)。
- s2:修前 clean、修後 blocked。
- s3:無修前對照(PATH 缺 dotnet,兩版行為相同)。
- s4:只驗修後。

## 逐類已看,無洞
- **提示注入**:建置紀錄檔、報告、涵蓋清單的訊息進入畫面前,都經 `_lint_show`(`_kill_esc` wide、hidden)。我實測 `\n`、`\r`、U+2028、U+202E、U+0085、U+007F、ESC、U+200B 全數換成 `\uXXXX`。「提醒:」固定前綴不受影響。外來文字回顯按單人框架放行。
- **越界與執行**:紀錄檔路徑經 argv list 傳遞,沒有 shell 插值。實測 out-dir 含空白、`'`、`()&`、`$()`、`#`、`^`:紀錄檔照常產生。含 `@(` 或 `"` 的路徑會讓建置失敗,有回 2 並合成報告。
- **清理**:只刪三個固定檔名,用 `lexists` 加 `os.remove`,對符號連結只刪連結本身。
- **改動前那一版的建置腳本會執行**:計劃寫明的已知行為,不單獨報。
- **正則**:`_DOTNET_BUILD_LINE_RE` 用 2 萬字元以上的病態行測過,沒有災難性回溯。

## 沒驗到的範圍
- 檔案命令路徑和 `.lumos/lint.json` 一律沒碰。
- 建置被逾時砍到一半:屬於環境類自動放行,我沒實測。
- 編譯器崩潰造成報告被截斷的情況:我認為可能被判成環境類而讓合成錯誤被丟掉,沒能造出實例,所以沒報。

## 看過的檔(r4-snapshot.patch 內)
- `scripts/lumos` 和 `scripts/test_lumos.py`:逐段讀過,並在工作樹實跑。
- `ARCHITECTURE.md`、`docs/command-reference.md`、`docs/指令參考.md`。
- 圖譜筆記:`Projects/CSharp後端平移總路線_計劃.md`、`Projects/CSharp檢查閘真的擋_計劃.md`、`Systems/guard-kill.md`、`Systems/lint-declaration-health.md`、`Systems/linter精選目錄.md`、`Systems/pitfalls-code-loop.md`、`Systems/pitfalls-lint-adapter.md`、`Verification/2026-12-05_CSharp檢查閘實機驗收.md`。
- 技能與手冊:`skills/csharp-idioms/SKILL.md`、`skills/lumos-code-loop/SKILL.md`、`skills/lumos-project-notes/commands/04-自檢與健康.md`、`06-代碼審與推送.md`、`07-安裝維運.md`、`INDEX.md`、`reference.md`。
- 其中 repair-review.patch 內有改的檔(計劃、兩篇 Systems、驗收紀錄、兩份 skill)我讀過差異。其餘文件快照只看改動主題,沒找到會讓照做者做錯的描述,除了 s1 提到的那句「不分落在哪支檔都擋」。
