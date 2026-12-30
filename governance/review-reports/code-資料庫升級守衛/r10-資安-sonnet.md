severity: clean

第 10 輪資安席:三類都看過,沒有講得出攻擊路徑的新發現。全部是讀程式得出的結論,沒有實跑任何測試、dotnet 或 lumos 指令。

## ① 提示注入:已看,無

- 框架清單現在每一項先過 `_line` 再去頭尾空白(`scripts/ef_guard.py` 的 `_facts`)。
- 快照與操作的文字照舊由 `_tidy` 接成一行,印出時逐行過 `_out_clean(ln, 600)`(`_efg_say_found`)。
- `_clip` 改成從不一樣的地方印起,開頭 120 字固定保留,每行仍帶 `- ` 或 `+ ` 前綴,專案文字生不出看起來像工具自己講的新行。
- 放行成功訊息的指紋與理由現在都過 `_out_clean`,解衝突時沒有退回未消毒的版本。
- 單一 `TargetFramework`(非清單)沒過 `_line`。這行這次沒改,來源是本來就能執行任意建置步驟的專案檔,不構成越界。

## ② 讀寫與執行越界:已看,無

**還原使用者的 git 環境**
- 只用在子程序的環境上,包括 dotnet(`_lint_spawn(..., user_env=True)`)和開工作樹那次 git(`_git_hook_env`)。
- `os.environ` 沒有被改。
- `_EfgHost` 自己要信任結果的 git 呼叫(`_lens_git`、`_ls_tree_items`、讀 blob)仍走入口防護,沒有哪一個跟著被還原。
- dotnet 那條路還原後,仍照 `_ledger_inherited` 拿掉掛鉤帶來的 `GIT_DIR`、`GIT_INDEX_FILE` 等。
- 副作用(不是資安問題):使用者用 `GIT_CONFIG_PARAMETERS` 這類帶進來的設定也會一起被拿掉。

**開工作樹與呼叫端守衛**
- 解衝突後兩邊都保住了:分支的程序群組版本,加上主線的掛鉤環境。
- 開工作樹會跑專案的 `post-checkout`,跟主線既有行為相同。
- 原始碼守衛放行 `_isolated_worktree_git_add` 的 `env=env`。危險方向(新呼叫端傳使用者環境)仍會被 `_gee_restored` 的名單抓到。

**名單合併**
- 下列清單裡 `review_cover.py` 與 `ef_guard.py` 兩項都在:`pre-commit`、`post-commit`、CI 的 ruff 清單、`_VENDORED_TOOLKIT`、git 路徑守衛清單。
- 放行檔分類是七份,我 grep 到的呼叫端都對得上。
- 沒有殘留的衝突標記。

**版本與雜湊**
- 兩個配套檔實算的 sha256 與 `_EF_GUARD_DIGEST`、`_EF_READER_DIGEST` 一致。
- 掛鉤與 lumos 的介面版本都是 4。
- 新掛鉤配舊 lumos:握手整次擋下。
- 舊掛鉤配新 lumos:舊掛鉤沒有 ef-guard 那一段,本機不會跑這道。這是握手只單向檢查的既有設計,每道新閘都一樣,不是這次引入的,所以不列發現。

**環境變數與連線字串外漏**
- 判不出的訊息與 notes 照舊過 `_kill_mask_creds`。
- 治理帳在有發現時只記件數。
- 差異清單本身(`f.text`,含預設值與註解文字)不遮。這些內容本來就提交在同一個 repo 裡,我講不出誰因此多拿到什麼,不列發現。

**遮簽章的新規則**
- 認得 `?`、`&`、`\u0026`、`&amp;` 與 `SharedAccessSignature=` 開頭的寫法。
- 每段量詞有上限或單向吃字元,讀起來是線性的,沒有回溯爆炸。
- 沒涵蓋整段再編碼的 `%26sig%3D` 與 `;sig=`。這兩種不是常見寫法,不列發現。

## ③ 一步就繞過的守衛:已看,無

- `LUMOS_SKIP_EF_GUARD` 已登記進單次略過名單。閘開著時略過會印出設定名並記 `skipped-env`,內部錯誤那條路也一樣。
- 閘沒開時不記,跟畫面一致。
- 掛鉤裡離開碼 3 記沒檢查,128 以上整支停下,其他非零一律擋。

## 證據包逐筆判讀

秘密掃描 60 筆,我逐筆看了命中那一行,**全部是誤報**。看過的行裡沒有任何一筆落在這次的 `r10-snapshot.patch`。

**帳本事件編號(4 筆)**:命中的是紀錄裡隨機的 `"token"` 流水編號,不是金鑰。
誤報: E3bbea49b3824, Ee3b783ab7eea, E95efc2dfff41, Eefa86afcc0e8 理由:帳本紀錄自己的流水編號

**同一批帳本行被抄進舊輪的 patch(35 筆)**:內容是同樣的 `head_sha`、`record_sha256` 紀錄行。
誤報: Ecd7414da5012, E7d5995b682a7, E1808617bde4c, E85d3ec105452, Ee6501cbef14c, Ed30f8a79b8fe, E4c26a96290b9, Ed70ce58fa7c4, E0825f08f1be2, Ea91bf106c4a8, E8c144b27cb1f, E9c850903da85, Ea456e26771a6, E947900c5e652, E9ee5cf37907c, E0899fadf3b56, E558f6315872f, E95e246a6970b, E93375b89eb09, E636c8bb0daa8, E9144e276b7bf, E0f3fdd85540f, Eca98c8792fe0, Efc970b567c66, Ea1cbdbdb45c7, E1932665a39c7, Ecb8690cc79d8, E849e3976fa73, E0da5f5b0cfbb, E0175ed00ec2e, E7aa44c212ef7, Efa9750715fb0, Eefa713908679, Eea6a5c8c30a8, Ea936461ca144 理由:帳本行的副本

**遮蔽功能的假帳密(21 筆)**:內容是 `curl -u admin:abc123XYZ https://x` 這類考題,主機是 `x`。
誤報: E7b53b95df081, E8f5cf8dc280b, E473e25e19d6c, Eaec6f563d06d, E60d3c252806a, E7fe7a844e857, Ef0882a3fe7cd, E919a1e864bee, Edd49f4c35f74, E3ee3434cd03e, E6b4fbbea612b, E39ba1a4affca, Ec5b0aeebbb43, E03e33c770855, E9c44caa2d5c3, Ed6bbc6826c65, E307e48e228be, E3a0f5abdaf2a, Ee7db079a4b2d, Ea9d70421c3f7, E62de8783b396 理由:測試用假帳密

其中 E39ba1a4affca 與 E307e48e228be 落在舊輪席報告裡。為了逐筆判,我只看了命中的那一行,沒有讀那兩份的其他內容。

其他證據:
- Ef73d9886e584、E90486b9f190b(資源):讀檔都在 `with` 裡且有讀取上限,與資安無關。
- 五題棧別檢核(Efd5da2dd1c6e、E876b46d7022a、Ef346573f6e5f、Eec3e726527a6、Ec13ee3166176):屬效能與資源,這一席不判。

## 三個核對問題

**① 原問題與 a–e 的修復有什麼行為證據?** 只有讀碼與考題內容,沒有執行證據。
- a:`tail` 考題那一列約 640 字、只差最後一字。照 `_clip` 走,起點落在倒數約 60 字,開頭、省略標記與結尾都印得出來。「列不出來」的措辭與多行框架名也有對應斷言。
- b:兩邊的清單項目都在,七份分類、介面版本 4、雜湊都對得上。
- c:新考題 `t_efg_project_sees_users_git_env` 斷言四個步驟與掛鉤看到的 `GIT_` 變數。
- d:指令名單與兩份指令參考都有 `ef-guard`,略過考題多了兩個現場。
- e:`test_108` 多了七個正例與兩個反例。

**② 正常、錯誤與相鄰路徑是否仍成立?** 就資安面讀到的部分成立,沒有發現放鬆的判定,也沒看到夾帶的無關改動。

**③ 新發現在修前、修後的結果?** 沒有新發現,不適用。歸因:無。

## 沒驗到的部分

- 沒跑任何測試;修補綁定檔也寫明 `fix_check` 當時沒跑。
- `.lumos/lint-waivers.json` 解衝突後是否為合法 JSON 只用眼看,沒有解析。
- 秘密掃描有一支太大或讀不到的檔沒掃到。
- 固定席節點上的合約測試沒有執行。
- 讀取器範本與 `ef_guard.py` 中這次沒改的部分,只讀了判斷資安問題需要的段落。

總結:最高等級 clean
