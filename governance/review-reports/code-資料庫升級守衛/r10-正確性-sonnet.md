severity: minor

只讀查證,沒有跑任何測試、dotnet 或 lumos 指令,也沒建臨時檔。

我沒找到會讓這道閘把「判不出」放行、或誤擋正確推送的新問題。找到的兩條都是文字沒跟著改。

### P1 健檢函式的說明仍寫「四種放行分開數」,實際已是七份

severity: minor
blocking: 否
引句:「四種放行分開數(_lint_waivers_split)。」
file: `scripts/lumos:58349`
依據: file: `scripts/lumos:58351`

- **位置**:`_lint_waivers_doctor_bits` 的說明寫四種。下一段程式解出 `lint, sit, choice, secret, contract, cfile, efmig` 七份,`front` 也列了七類。
- **失敗場景**:接手的人照說明以為只有四類,新增一類時漏改健檢的某一段。
- **歸因**:有證據的原有漏查。這一行在兩版差異裡是沒動的上下文,接主線解衝突時只改了它下面的解包與清單。

### P2 計劃〈範圍〉11 仍寫「名單與五類」

severity: minor
blocking: 否
引句:「測試裡寫死的道數、名單與五類」
file: `docs/lumos-toolchain-knowledge/Projects/資料庫升級守衛_計劃.md:165`
依據: file: `scripts/lumos_tests/test_127_contract_diff.py:886`

- **位置**:同一句前半已改成「放行檔新一類的切法」,後半的「五類」沒改。考題現在驗的是七份。
- **失敗場景**:下次照這份清單盤點要改哪些考題的人,會拿錯類數去找。
- **歸因**:有證據的原有漏查。修前那一行已有同樣字眼,這次改了同一行但沒改到它。

## 三問

**① 上一輪的小問題修好了嗎?** 讀程式看是修了,但都沒有實跑證據。

| 修補 | 逐行走的結果 | 對應考題(未實跑) |
|---|---|---|
| 太長的項目從不一樣的地方印起 | 兩項約 625 字、只差尾字時,起點約在第 579 字,窗口蓋得到 `DefaultValue=1/0`;修前兩行都在第 400 字截掉,看起來一樣 | `t_efg_restore_snapshot_line_lists` 的 `tail` |
| 框架名接成一行 | 輸入 `"net8.0;\n    net9.0"`,修後得到 `['net8.0','net9.0']` | `t_efg_framework_and_args` |
| 列不出來的差異講明 | 兩句訊息都改了,指紋用的是未截斷的原始列,不受影響 | `seed_only` 那兩題 |
| 外鍵刪除行為考題 | 考題集裡的 `Good07` 形狀對得上替換用的樣式 | `t_efg_real_restore_lists`(需要真的 .NET) |

**② 有沒有弄壞別的行為、夾帶無關改動?** 沒看到。

- **七份切法**:呼叫端都已改成解七份;`[3]`、`[4]`、`[5]` 的位置沒動,`efmig` 在 `[6]`。
- **放行流程**:`_lint_waive_prep` 裡 `efmig:` 與 `choice-file:` 前綴不重疊;`_sec`、`_con` 拿掉後由 `_alone` 接手,三類的事件 scope 與訊息仍在。
- **兩條 git 環境路徑**:`dotnet` 走 `user_env=True`,開工作樹兩個分支都帶 `env=env`。既有守衛分別盯得住呼叫端與轉傳。
- **介面版本**:掛鉤與 lumos 都是 4,假 lumos 與相關斷言同步改了。
- **指紋**:`shasum` 算出的 `ef_guard.py`、讀取器、`review_cover.py` 與 lumos 釘住的值一致。
- **放行檔**:`jq` 解得開,641 筆、鍵沒有重複。
- **主線內容**:文件裡解衝突的兩段保住了主線那側的補述與 `[test:]` 標記。
- **簽章遮蔽**:走過考題的正例與兩個反例(`sig=Foo(int)`、`signature=(II)V`),符合預期。
- **略過登記**:14 個名字、兩個讀取點(`_efg_main`、`cmd_ef_guard`)與新增的兩個現場對得上。

**③ 跟旁邊同類的做法一不一樣?** `_EfgHost.run` 與 `_isolated_worktree_git_add` 的還原寫法跟主線同類呼叫一致。這批沒有新增檔。

## 角色題

- **be-api-compat**:消費專案的舊 lumos(介面版本 3 以下)配新掛鉤,會在握手時整次擋下並叫人更新,是刻意的。`_lint_waivers_split` 回傳從六份變七份,repo 內呼叫端與考題都已跟上。
- **be-authz**:沒有端點。`efmig` 放行仍不含在 `--ack --all`,看過標記的門檻沒有放寬。

## 固定席筆記與表態

| 筆記 | 判定 |
|---|---|
| `bound-tests-gate` 的合約 | 不影響:合約測試怎麼跑沒改 |
| `guard-kill` 的兩條合約 | 不影響:只多一條遮蔽樣式,離開碼與 `--json` 輸出路徑沒改 |
| 授權與歸屬 | 不影響:工具清單沒加授權檔,`ef_guard.py` 有 SPDX 標頭 |
| `lumos-cli-read` | 不影響:搜尋濾網沒改 |
| 三篇事故(canary、main 直推、消費端假紅)與測試執行器 | 看不出受影響 |
| 只列名的其餘節點 | 沒有逐篇讀 |

- **表態記錄**:`py-eventloop`、`py-parallel`、`py-hotpath` 的 na 與程式相符。`py-memory` 的上限讀取確實存在(`scripts/ef_guard.py` 讀結果檔時讀 `RESULT_MAX + 1`)。`py-external` 綁的考題沒有實跑。

## 證據逐條

- **pitfalls**:`誤報: Ef73d9886e584, E90486b9f190b 理由:兩處的檔案都用 with 開啟,且讀取有大小上限。`
- **pitfalls-stack**:
  - `Efd5da2dd1c6e`、`Ec13ee3166176`:沒有非同步或並行,不適用。
  - `Ef346573f6e5f`:一次推送跑一次,不適用。
  - `E876b46d7022a`:`dotnet` 有整次推送的時間上限。
  - `Eec3e726527a6`:畫面輸出與結果檔都有上限。
- **秘密掃描**:60 筆逐筆看過命中行,全部誤報。另有 1 支太大或讀不到的檔沒掃到,證據包沒說是哪支,我沒查。

**A. 帳本事件編號(4 筆)**:命中的是修正關卡紀錄的 `token` 欄,是 32 位十六進位的事件編號,用來去重,不是憑證。

`誤報: E3bbea49b3824, Ee3b783ab7eea, E95efc2dfff41, Eefa86afcc0e8 理由:帳本事件編號。`

**B. 審查材料裡抄到的同一種紀錄(35 筆)**:逐筆比對過,`token` 值都是 32 位十六進位。

| 卷證檔 | 編號(行號) |
|---|---|
| `r2-repair.patch` | Ecd7414da5012(80)、E7d5995b682a7(87)、E1808617bde4c(94) |
| `r2-snapshot.patch` | E85d3ec105452(318)、Ee6501cbef14c(325)、Ed30f8a79b8fe(332) |
| `r3-repair.patch` | E4c26a96290b9(36) |
| `r3-snapshot.patch` | Ed70ce58fa7c4(333)、E0825f08f1be2(340)、Ea91bf106c4a8(347)、E8c144b27cb1f(368) |
| `r4-snapshot.patch` | E9c850903da85(348)、Ea456e26771a6(355)、E947900c5e652(362)、E9ee5cf37907c(383) |
| `r5-snapshot.patch` | E0899fadf3b56(377)、E558f6315872f(384)、E95e246a6970b(391)、E93375b89eb09(412) |
| `r6-snapshot.patch` | E636c8bb0daa8(393)、E9144e276b7bf(400)、E0f3fdd85540f(407)、Eca98c8792fe0(428) |
| `r7-snapshot.patch` | Efc970b567c66(407)、Ea1cbdbdb45c7(414)、E1932665a39c7(421)、Ecb8690cc79d8(442) |
| `r8-snapshot.patch` | E849e3976fa73(422)、E0da5f5b0cfbb(429)、E0175ed00ec2e(436)、E7aa44c212ef7(457) |
| `r9-snapshot.patch` | Efa9750715fb0(437)、Eefa713908679(444)、Eea6a5c8c30a8(451)、Ea936461ca144(472) |

**C. 遮蔽功能的考題假帳密(21 筆)**:內容是對主機 `x` 的假 `curl` 帳密,來源是 `test_108_choice_cov.py` 的考題,或抄到它的材料。

| 卷證檔 | 編號(行號) |
|---|---|
| `r2-repro.txt` | E7b53b95df081(106)、E8f5cf8dc280b(108)、E473e25e19d6c(109) |
| `r3-repair.patch` | Eaec6f563d06d(750)、E60d3c252806a(751) |
| `r3-snapshot.patch` | E7fe7a844e857(4174)、Ef0882a3fe7cd(4175) |
| `r4-snapshot.patch` | E919a1e864bee(4263)、Edd49f4c35f74(4264) |
| `r5-snapshot.patch` | E3ee3434cd03e(4358)、E6b4fbbea612b(4359) |
| `r5-資安-sonnet.md` | E39ba1a4affca(92) |
| `r6-snapshot.patch` | Ec5b0aeebbb43(4417)、E03e33c770855(4418) |
| `r7-snapshot.patch` | E9c44caa2d5c3(4497)、Ed6bbc6826c65(4498) |
| `r7-正確性-sonnet.md` | E307e48e228be(190) |
| `r8-snapshot.patch` | E3a0f5abdaf2a(4617)、Ee7db079a4b2d(4618) |
| `r9-snapshot.patch` | Ea9d70421c3f7(4656)、E62de8783b396(4657) |

為了判這兩筆命中,我讀了 `r5-資安-sonnet.md` 第 92 行與 `r7-正確性-sonnet.md` 第 190 行,各只讀那一行,沒有讀這兩份報告的其他內容。

## 沒驗到的

- 所有考題都沒跑,包括需要真的 .NET 的那幾支。
- `_HOOK_API_PIN` 的指紋 `f15c088774bee87b` 要跑 Python 才算得出,沒核對。
- 新放行的告警指紋 `ea83876bf356af8e` 沒有跑告警工具對過。
- `ef_guard.py` 只重讀了問 EF Core、比對與差異清單那幾段,沒有整支重走。
- `dotnet` 的環境在還原之後,仍會拿掉 `GIT_NO_REPLACE_OBJECTS` 這類綁版本庫的變數,即使是使用者自己設的。我看不出實際後果,不列為發現。

總結:最高等級 minor
