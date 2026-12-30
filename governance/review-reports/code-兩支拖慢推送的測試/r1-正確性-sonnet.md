我沒找到 major。三條宣稱裡,②在大批改動時不成立,①有少見的誤報,③沒有推翻。

我單支跑過 `t_tsplit_no_undefined_names`、`t_tsplit_keys_suite_part_guards`、`t_macrobench_threshold_bad_file`、`t_old_versions_read_through_one_door`,全綠。證據包沒有 E 開頭的項目可引。我的暫存資料夾已刪,repo 裡沒有改任何東西。

**B1**
severity: minor
blocking: 否
引句:「不管改到哪一個分檔,推送前都要挑到,不能等線上檢查。」
依據:
- 我用現在的挑選程式和耗時表,重放最近 60 個合併裡有改到分檔的 41 個範圍。#450 到 #456 全部挑到四支守衛。
- #411 漏掉 `t_old_versions_read_through_one_door`:改到的測試有 177 支,讀原文的守衛只收進 23 支。
- #407(拆檔那次,改到的測試 919 支)四支全漏。
- 原因是改到的測試先吃掉 20 分鐘上限,守衛被擠掉。所以「改到任何分檔一定挑到」只在改動小時成立。新測試的第二條斷言只用三個關鍵字,改到的測試很少,測不到這種情況。
- 雲端全套仍會抓到,略過的支數也會印出來,所以列 minor。

佐證 file: `scripts/test_lumos.py:137`、`scripts/lumos_tests/test_142_secgap_diff.py:1506`

**B2**
severity: minor
blocking: 否
引句:「ok = in_class if x.get_type() == "class" else known」
依據:
- Python 3.14.6 上,`class A:` 裡有 `class Inner`,方法寫 `def make(self) -> Inner:`。這段能正常執行,新檢查卻報 `A.__annotate__ 用到沒定義的 Inner`。類別層變數拿來當註記(`y = int` 後接 `x: y = 1`)也一樣。
- 原因是 3.14 的註記有自己的一層作用域,symtable 把類別裡的名字標成全域。舊檢查看位元碼,不會報這個。
- 另有兩個更刻意的誤報:最外層推導式裡用 `:=` 綁的名字被函式使用;類別本體用 `__firstlineno__`。
- 現有測試分檔沒有踩到(整套檢查是綠的),遇到的機會低。

佐證 file: `scripts/lumos_tests/test_142_secgap_diff.py:1549`

**B3**
severity: minor
blocking: 否
引句:「[代價:每次改到分檔,推送前多跑三支]」
依據:
- 我拿舊規則和新規則比對所有含 `_SUITE_DIR.glob(` 的測試。新增被認成守衛的是五支,不是三支:`t_tsplit_bundle_compiles`、`t_tsplit_keys_suite_part_guards`、`t_tsplit_no_undefined_names`、`t_tsplit_module_names_once`、`t_old_versions_read_through_one_door`。
- `t_tsplit_growth_reminders` 舊規則本來就會挑到,不算新增。
- 耗時表裡其中四支合計約 43 秒,`t_tsplit_keys_suite_part_guards` 不在表裡,我單跑是 5.8 秒。

佐證 file: `docs/lumos-toolchain-knowledge/Systems/測試執行器.md:64`

**其他查過、沒有列為發現的**
- **壞門檻檔測試(宣稱③):**原有 18 條斷言的名稱與判準都還在,有些更嚴。同程序入口會還原環境變數、`sys.argv` 和工作目錄。21 種案例的計數與筆記相符。我沒有另外改壞主程式重驗筆記裡「20 種全紅」那句。
- **解析不了的檔(宣稱①):**會紅並點名,測試本身有覆蓋。
- **沒有分檔的消費專案:**`t_tsplit_no_undefined_names` 現在只跑考題,不再查整套測試,比改前弱。這是程式註解寫明的取捨,我沒有實際裝一個消費專案去跑。

最嚴重等級:minor,共 3 條(B1、B2、B3),沒有 major。
