severity: major

## F1 範本把整個 `hooks` 資料夾做成捷徑時,開複本仍會蓋掉使用者共用的 post-checkout

severity: major

blocking: 是

引句:「(hooks / hook.name).unlink(missing_ok=True)         # 使用者的 git 範本可能放了同名捷徑,跟著寫會改到捷徑指的檔」

依據: repro: `evidence clone`,git 範本的 `hooks` 是指向 `shared/` 的捷徑(`shared/post-checkout` 原內容是 `# user shared hook`),修後與修前各跑一次

```
(修後 e8875e2c)
複本開在 …/t/dst,停在 a6b4baf0…,不放審查證據(…)
rc=0
lrwxr-xr-x … …/t/dst/.git/hooks -> …/t/shared
#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
(修前 f07159e8,先把 shared/post-checkout 還原成使用者內容再跑)
rc=0
#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Enzo Hsieh
```

- **問題**:git 套範本時照抄捷徑,複本的 `.git/hooks` 就指向使用者的共用資料夾。`hooks.mkdir(exist_ok=True)` 照過,`unlink` 與 `write_bytes` 落在那個資料夾裡。使用者自己的掛鉤被換成我們的,指令回 0、沒有任何提示。
- **範圍**:位置在 `scripts/evidence_sparse.py` 的 `Tree.clone`。這次修補只擋了「單一檔是捷徑」,同一類的「資料夾是捷徑」還在。要有人用這種範本寫法才會遇到(例如把範本的 `hooks` 連到 dotfiles),不常見,但遇到就是蓋掉複本外的使用者檔案。
- **建議**:`hooks.is_symlink()` 時先 `hooks.unlink()`(只拿掉捷徑)再 `mkdir`。`t_evslim_clone` 補一個「範本的 hooks 是捷徑」案例。
- **歸因**:有證據的原有漏查。兩版用同一個重現指令,結果相同。

## F2 修補新加的「全零不算找不到」沒有測試守著,拿掉後 189 項全綠

severity: major

blocking: 是

引句:「if trunk and not _ZERO_SHA_RE.fullmatch(a) and _lens_full_sha(root, a) is None:」

依據: repro: 在自己的小複本把該行改成 `if trunk and _lens_full_sha(root, a) is None:`,再跑 `python3.14 scripts/test_lumos.py -k t_evslim`

```
== zero [t_evslim] rc=0 [] 189 passed, 0 failed
```

- **問題**:改壞之後,第一次把主線推上遠端(舊值全零)時 `_lens_full_sha` 回 None,會被擋成「在本機找不到,先 git fetch」。fetch 解不了,這道閘又沒有單次略過,新開 repo 的專案會一直推不上去。
- **為什麼算必要行為**:計劃〈範圍〉8 寫明「找不到主線也沒有舊值,就全部算新的」。
- **現況**:目前程式行為是對的,缺的是守衛。現有的全零案例都推 `refs/heads/f`,不是主線。
- **建議**:`t_evslim_size_tree` 補一條「`old="0"*40`、`ref="refs/heads/main"`、沒超過 → 回 0」。
- **歸因**:未判定。這個條件是修補新增的,修前沒有這一行,談不上回歸或原有漏查。

## F3 在主目錄收證據被擋時,提示叫你改的路徑照做還是被擋

severity: minor

blocking: 否

引句:「把掛鉤路徑改成主目錄那份的絕對路徑再試:git config core.hooksPath <主目錄>/scripts/hooks」

依據: repro: 在小 repo 的主目錄先設相對路徑跑 `evidence slim`,照提示改成 `<主目錄>/scripts/hooks` 的絕對路徑再跑

```
擋下:沒有瘦身:git 掛鉤用的是這個工作區自己的檔(…/t/src/scripts/hooks),…
  把掛鉤路徑改成主目錄那份的絕對路徑再試:git config core.hooksPath <主目錄>/scripts/hooks
(改成絕對路徑後)
擋下:沒有瘦身:…(同一段)
  把掛鉤路徑改成主目錄那份的絕對路徑再試:git config core.hooksPath <主目錄>/scripts/hooks
rc=2
```

- **問題**:要收的工作區就是主目錄時,擋下本身合理,但提示和手冊 06 那一列給的改法無效,會原地打轉。
- **建議**:這種情況改講「主目錄不能用自己樹裡的掛鉤收」,或叫人把掛鉤放到 `.git` 底下。
- **歸因**:未判定。修前同樣擋下但沒有這句提示,提示是這次新增的;我沒有用修前版本重跑這個情境。

## 三問

**① 原問題的修復效果**

修後 `-k t_evslim` 是 189 passed、0 failed。另在小複本逐一改壞,下列各項都轉紅:

| 案例 | 改壞什麼 | 結果 |
|---|---|---|
| a1 | 拿掉主線舊值找不到的判斷 | 紅 |
| a2 | 拿掉 `unlink` | 紅(單一檔捷徑有修好,資料夾捷徑見 F1) |
| a4 | 雲端指令加 `\|\| true`;起點改成 `$TIP` | 兩個都紅 |
| a5 | 「讀不懂就照 block」拿掉 | 紅 |
| a6 | 推送掛鉤不看列檔失敗 | 紅 |
| a7 | 放不回來時改成離開碼 1 | 紅 |

a6 的提交前那一半我只看到測試綠、讀過掛鉤程式,沒有做改壞。我沒有拿新測試直接跑修前程式碼。

另外這些改壞也都轉紅:放寬記帳、「照遠端主線」提示、擋下記帳、已知主線清單、已瘦的工作區不重寫、例外分兩段接。

**② 正常、錯誤與相鄰路徑**

- **`_es_judge`**:非主線不受新判斷影響。主線舊值找得到照舊。找不到時,block 模式擋、warn 模式只印。推標籤不算主線。舊值全零照舊(但沒守衛,見 F2)。雲端推主線若是強推、`before` 不在 clone 裡,現在會紅,這符合「判不出不當通過」。
- **`_es_settings`**:擋、放行的結果與抽出前相同。印出的提醒文字略改。多出的行為是放寬時記一筆 `relax-deferred`,寫法與秘密掃描一致。
- **開複本前先刪同名**:
  - 不存在:正常。
  - 單一檔捷徑:修好。
  - 資料夾:修前修後都回 2、講半套留著。
  - 唯讀檔範本:修前修後都回 0。
- **preserve 五例**:修後測試全綠。「修前為綠」我沒有重跑,未判定。
- **手冊與家筆記**:除 F3 外沒看到照做會錯的句子。自動跑的那張表,提交前的擋與提醒項數對得上。

**③ 新發現的修前、修後結果**
- F1:修前、修後都蓋掉。
- F2:修前沒有這個條件。
- F3:修前沒有提示。

## 固定席筆記、角色卡、證據包

- **`bound-tests-gate`、`guard-kill`、`lumos-cli-read`、`lumos-cli-lifecycle` 的合約**:修補沒碰它們綁定的 code-loop check、guard kill、search、re-inject 路徑,判不影響。合約測試我沒有另外跑。
- **`審查證據補取`**:新增兩句與程式行為一致。F1 是它沒涵蓋到的邊界。
- **`pitfalls-code-loop`、`每支檔有家`、code-loop 守衛盲區事故、其餘只列名的節點**:修補沒改分級、認家或掛鉤本體,判不影響;只列名的那些我沒有逐篇讀。
- **be-api-compat**:`evidence check` 的離開碼語意不變。新增的擋下情況只有「主線舊值本機找不到」,治理帳多一種既有的 `relax-deferred` 紀錄。
- **be-authz**:沒有端點或資料授權面,不適用。
- **E876b46d7022a 與表態**:修補沒有新增對外呼叫,新增的只有本機 git 查詢,走既有包裝。表態在這次修補範圍內成立。

我自己那層暫存資料夾已刪除,repo 的 `git status` 是乾淨的。

總結:最高等級 major,blocking 2 條(F1、F2),minor 1 條(F3)。
