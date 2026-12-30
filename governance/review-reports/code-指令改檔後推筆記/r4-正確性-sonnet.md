severity: major

### F1 第一份快照沒拍成後,指令前不再補拍,git 恢復後下一條指令改的檔推不到筆記

severity: major
blocking: 是
依據: repro: 下面這段考題加在複本的 `scripts/lumos_tests/test_command_notes.py`,跑 `python3.14 scripts/test_lumos.py -k t_zzseat_probe`

```
with _cn({"src/f1.py": "x\n"}) as c:
    c.note("src/f1.py")
    c.fake_git('case "$*" in *ls-files*) exit 1;; esac')
    c.run("ls")                      # 前後兩次都沒拍成
    (c.bin / "git").unlink()         # git 好了
    print(c.run("echo 2 > src/f1.py; GIT commit -qam y"))
    print(repr(c.run("ls")))

輸出(2f3bd20ef):
這條指令改了哪些檔沒看到(先前的紀錄不在、讀不了或對不上了),已經重新記下現在的樣子,下一條指令起恢復正常。目前沒有還沒提交的程式檔。
''
```
引句:「dirty = self.shoot(root, tell=not new, old=st)」

**怎麼壞的:**
- `look()` 在第一份快照失敗後,把一份 `shot=False` 的狀態存進檔案。
- 下一條的 `before()`(`scripts/hooks/claude/command-notes-hook.py` 約 347、350 行)只看 `path(root).exists()`,檔案在就不拍。
- 結果指令前 git 明明是好的,卻沒拍。指令後 `first()` 拍到的是改完的樣子。
- 這次改的檔永遠不推。指令裡有提交時,連檔名都不列。
- 連續 3 次失敗、停 10 分鐘之後的第一條指令也一樣。實跑結果是只列檔名、不推筆記。

**最小改法:** `before()` 的兩處判斷改看「存檔裡有沒有 `shot`」,並帶 `old=` 呼叫 `shoot`,免得丟掉待推和計數:

```
if (self.book.load(root) or {}).get("shot"): continue
...
old = self.book.load(root) if got else None
if got and not (old or {}).get("shot"): ... self.shoot(root, tell=lost, old=old)
```

我在複本套了這個改法:
- 同一個案例有推 `src/f1.py` 的筆記,停 10 分鐘後的那條也有推。
- `-k t_cmdpush_failure_is_told`、`-k t_cmdpush_broken_state`、`-k t_cmdpush_promise` 分別是 21、24、9 passed,0 failed。

歸因:有證據的原有漏查。把複本的 `scripts/hooks` 換回 `fab884eee`,跑同一支 probe,第二、三段同樣沒推筆記。

### F2 守衛 `_gee_hardened_first` 新增的推理有一處會放行

severity: minor
blocking: 否
依據: file: `scripts/lumos_tests/test_git_entry_env.py:987`
引句:「todo += [(name, True) for name in top if any(harden(x) for x in outer)]」

有一條資安發現,細節在保密段。

歸因:有證據的修復回歸(指令與結果在保密段)。

### F3 搶不到鎖那句的「有沒有快照」改成「有沒有存檔」,考題照綠

severity: minor
blocking: 否
依據: repro: 把 `self.again(bool((self.book.load(root) or {}).get("shot")))` 改成 `self.again(bool(self.book.load(root)))`,跑 `-k t_cmdpush_promise` 與 `-k t_cmdpush_parallel_commands`

```
9 passed, 0 failed
21 passed, 0 failed
```
引句:「這條指令改了哪些檔這次沒看到;" + self.again(bool((self.book.load(root) or {}).get("shot")))」

考題只驗了「存檔刪掉」和「有快照」兩種。「存檔在、但 `shot=False`」(第一份沒拍成之後又搶不到鎖)沒有驗。改壞後會說「下一條指令會再看一次」,違反 S20。在「搶不到鎖、沒有快照」那組加一個「存檔在但沒有快照」的情境即可。

歸因:未判定(這行是修補新增的,沒有修前版本可比)。

## 三問

1. **k1、k2 修好了嗎?**
   - k1:講出來的話修對了。同一支 probe 在 `fab884eee` 說「下一條指令會補看」和「恢復後會補看」,在 `2f3bd20ef` 說「補不到」;`-k t_cmdpush_promise` 9 passed。但同一條路上還有 F1。
   - k2:認載入寫法的名單已整組拿掉。把 `_changedfiles.py` 最外層的防護換成 `pass`,守衛的判定函式列出多處沒防護的 git;原樣時一條都沒有。
2. **有沒有弄壞別的行為?** 我只找到 F2 這一處守衛變鬆。沒看到夾帶無關改動。
3. **新函式跟旁邊同類做法一不一樣?** `again()` 被三處共用,停 10 分鐘那句另外寫,語意一致。`first()` 用例外物件的 `kept` 傳狀態,沒發現問題。

## 固定席筆記

派工詞說固定席沒附上。我在複本跑 `lumos impact --diff`,列出固定席 25 篇。下面是按改動範圍分組判的,**沒有逐篇打開讀**:
- `Systems/指令改檔偵測`、`Projects/指令改檔後推筆記_計劃`:受 F1 影響。S20 的字面有滿足,但「筆記不可以默默沒推」這個目的在 F1 的路徑上落空(有講沒看到,筆記仍沒推)。
- `Systems/hook信任邊界`:防護搬家後,我沒找到載入 `_changedfiles` 之前開 git 的路。守衛本身見 F2。
- 測試類(測試執行器、測試假綠形態、test-quality-handbook):新考題用各自的臨時目錄;假綠缺口見 F3。
- 其餘(授權與歸屬、design-loop、canary-audit、slim 系列與各計劃):只因考題檔被牽到,這次沒改它們管的行為,判不影響。

## 看過、沒發現問題的

- `_project` 只用 `_has_graph`;`_hookevent.record` 不開 git;失敗時載入 `impact-hook.py` 只用 `_voice_once`。這三條是讀碼判的。
- `_harden_git_env` 叫兩次只是重複附加設定項。新掛鉤這個程序裡不會跑到改檔前掛鉤的 `main`。
- 搶不到鎖時不持鎖讀存檔:存檔用 `os.replace` 換上,讀不到半份。
- 兩張角色卡(對外 API、授權):沒有端點;存檔版本與欄位沒變。

**沒驗:** 全套測試、Windows、Codex 實機、新考題在高負載下重複跑的穩定度(只各跑過一次,當時負載約 21–23)。實驗資料夾已刪。

**總結:** k1 的訊息修對了,但第一份快照失敗後指令前不補拍,會讓下一條改的檔推不到筆記(F1,原本就有);另有兩條 minor。
