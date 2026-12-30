severity: major

### F1 條款 [S20] 新補的括號說「停下後恢復會講先前那段沒看到」,有快照時程式不會講(be 角色卡兩題都沒對上)

severity: major
blocking: 是
依據: repro: 在複本的 `scripts/lumos_tests/test_command_notes.py` 尾端加下面這支探針,再跑 `python3.14 scripts/test_lumos.py -k t_zzprobe_stop_recover`

```
def t_zzprobe_stop_recover():
    for first in ("有快照", "沒有快照"):
        with _cn({f"src/f{i}.py": "x\n" for i in range(5)}) as c:
            c.note(*(f"src/f{i}.py" for i in range(5)))
            if first == "有快照": c.run("ls")
            c.fake_git('case "$*" in *ls-files*) exit 1;; esac')
            said = [c.run(f"echo {i} > src/f{i}.py; GIT commit -qam x") for i in range(3)]
            c.fake_git(""); c.spy = {"clock": 601}
            said.append(c.run("echo 3 > src/f3.py; GIT commit -qam x"))
            for i, s in enumerate(said):
                print("PROBE", first, i, [l for l in s.splitlines() if "看" in l or "恢復" in l or "的家" in l])
```

輸出節錄(整理過,第 4 條只列筆記名;探針本身沒寫斷言,所以執行器另報 1 failed):

```
有快照 0: 這條指令改了哪些檔沒看到(列檔的 git 失敗);下一條指令會再看一次。
有快照 1: (不講)
有快照 2: 連續 3 次看不到改了哪些檔(…),先停 10 分鐘再試;恢復後會再看這段期間變的檔。
有快照 3: 只推 f0、f1、f2、f3 四篇家筆記,沒有任何「沒看到」
沒有快照 3: 推 f3 的家 +「先前改了哪些檔沒看到(…),這條起恢復正常。」
```

引句:「有快照時只應說下一條會再看一次(連續第二次不重講,第三次講停下、恢復時講先前那段沒看到)」

歸因:有證據的修復回歸(條款文字)。`git diff 90891dd53..651611aed -- docs/lumos-toolchain-knowledge/Projects/指令改檔後推筆記_計劃.md` 顯示修前的 [S20] 沒有這個括號,整段是本輪新增。程式兩版相同。

- **問題**:括號接在「有快照時」那一句裡,但有快照的停下再恢復,是直接把漏掉的檔補推出來,不講「先前那段沒看到」。
- **跟其他依據打架**:同一支考題的手推表 `want()` 在這條路上要求不講(只有重拍過,`gap` 才會成立),考題也照這個通過。
- **後果**:照條款去改程式,會對使用者說「沒看到」,同時又把那些檔推出來,考題也會翻紅。
- **同一個誤解的來源**:`r6-intake.md` 的 t3 列寫「第三次停下、恢復時都會講」,這只在沒有快照時成立。
- **最小改法**:改成「(連續第二次不重講,第三次講停下;有快照的恢復後直接補推、不另外講;沒有快照而重拍的,才講先前那段沒看到)」。

## 尾端固定席筆記

派工詞這次沒附固定席節點。我在複本跑了 `lumos impact --diff 90891dd53..651611aed`,列出的 50 多篇大多由接主線帶進來的檔牽出,照共同要求不在本輪範圍,我沒有逐篇打開看。

本輪自己的改動是考題、條款文字、檢查放行清單和審查卷證:
- **正式程式的合約筆記**(含 [[Systems/指令改檔偵測]] 描述的行為):不影響,`scripts/hooks/` 與 `scripts/lumos` 本輪沒改(依派工與共同要求)。
- **指令改檔後推筆記_計劃**:受 F1 影響。
- **[[Systems/測試假綠形態]] 一類**:改到的兩處假 git 信號與不改檔考題,沒看到照綠的情形(見下)。

## 三問

**1. 第六輪的重大問題(t1)修好了嗎?修好了。** 在複本把 `if got["moved"] or dirty:` 分別改壞,各跑 `-k t_cmdpush_failure_orders`:
- 只留 `got["moved"]`:42 過、2 紅,紅的正是兩題「不改檔的指令」(得到 `[[], [1], [], [], []]` 與 `[[1], [0], [0]]`)。
- 只留 `dirty`:多條「失敗順序」翻紅。

**2. 有沒有弄壞別的行為、夾帶無關改動?**
- **假 git 信號**:`*--verify*commit*` 只會中 `_Scan.commits` 那一次 `rev-parse --verify <提交>^{commit}`。`_list` 與 `_wt_changed_nofilter` 的 `rev-parse` 只查 `HEAD`,所以不會搶先觸發。
- **信號沒觸發會不會照綠**:依讀碼不會,重拍會成功,「補不到」的斷言會紅。這一項我沒有實跑改壞。
- **兩題實跑**:`t_cmdpush_promise_only_with_snapshot` 12 過、0 紅;`t_cmdpush_retaken_before_command` 21 過、0 紅。各只跑一次,沒驗穩定性。
- **順序篩選**:手算 `not (a == LIST and DIFF in (b, c))`,留下 5 組前綴,共 15 種。被排掉的都是中途補拍、次數重算、停不下來的,它們仍在 27 種裡。
- **無關改動**:`lint-waivers.json` 在快照裡看到的衝突記號是刪除行,修後版本裡沒有衝突記號。

**3. 有沒有新函式?** 沒有。

## 沒驗的
- 整套 `-k t_cmdpush` 沒跑。
- 只改壞了 `advance()` 的存檔條件,其他改壞點只讀碼推。
- 沒在舊版(修前)上跑考題。
- 第一次沒看成有快照、第二次才發現快照記的提交不見且重拍失敗時,依讀碼第二次不講(既有行為,本輪沒動,沒有實跑)。

我的實驗資料夾 `/tmp/lumos-seat-work/code-指令改檔後推筆記/正確性-sonnet` 已照指令刪除。

一行總結:t1 確實修好,考題改動沒找到照綠的地方;本輪新補的 [S20] 括號跟程式和手推表不一致,需要改字。
