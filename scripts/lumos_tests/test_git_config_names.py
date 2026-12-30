# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_git_config_names:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
import os
import subprocess


# ═══ git 換版多出新設定名時提醒重看:有些設定的值會被 git 當成程式執行,入口的防護是照看過的名字列的 ═══
# 看過的名字(全部小寫):git 2.54 的 git help --config,加 2.56.1 官方文件的設定名;2026-12-29 逐條看過 2.56.1 多出來的 18 個,值都不會被當成程式執行。
# 新名字怎麼處理:讀 https://git-scm.com/docs/git-config 那一條,值(或它打開的別項)會執行程式就先補防護與考題,再把名字加進來。
_GCN_SEEN = """
add.ignoreerrors alias.* alias.*.command am.keepcr am.messageid am.threeway apply.ignorewhitespace apply.whitespace attr.tree author.email author.name
bitmappseudomerge.<name>.decay bitmappseudomerge.<name>.maxmerges bitmappseudomerge.<name>.pattern bitmappseudomerge.<name>.samplerate
bitmappseudomerge.<name>.stablesize bitmappseudomerge.<name>.stablethreshold bitmappseudomerge.<name>.threshold blame.blankboundary blame.coloring
blame.date blame.ignorerevsfile blame.markignoredlines blame.markunblamablelines blame.showemail blame.showroot branch.<name>.deletemerged
branch.<name>.description branch.<name>.merge branch.<name>.mergeoptions branch.<name>.pushremote branch.<name>.rebase branch.<name>.remote
branch.autosetupmerge branch.autosetuprebase branch.sort browser.<tool>.cmd browser.<tool>.path bundle.* bundle.<id>.* bundle.<id>.uri
bundle.heuristic bundle.mode bundle.version checkout.defaultremote checkout.guess checkout.thresholdforparallelism checkout.workers clean.requireforce
clone.defaultremotename clone.filtersubmodules clone.rejectshallow color.advice color.branch color.diff color.grep color.interactive color.pager
color.push color.remote color.showbranch color.status color.transport color.ui column.branch column.clean column.status column.tag column.ui
commit.cleanup commit.gpgsign commit.status commit.template commit.verbose commitgraph.changedpaths commitgraph.changedpathsversion
commitgraph.generationversion commitgraph.maxnewfilters commitgraph.readchangedpaths committer.email committer.name completion.commands core.abbrev
core.alternaterefscommand core.alternaterefsprefixes core.askpass core.attributesfile core.autocrlf core.bare core.bigfilethreshold
core.checkroundtripencoding core.checkstat core.commentchar core.commentstring core.commitgraph core.compression core.configlocktimeout
core.createobject core.deltabasecachelimit core.editor core.eol core.excludesfile core.filemode core.filesreflocktimeout core.fsmonitor
core.fsmonitorhookversion core.fsync core.fsyncmethod core.fsyncobjectfiles core.gitproxy core.hidedotfiles core.hookspath core.ignorecase
core.ignorestat core.lockfilepid core.logallrefupdates core.loosecompression core.maxtreedepth core.multipackindex core.notesref core.packedgitlimit
core.packedgitwindowsize core.packedrefstimeout core.pager core.precomposeunicode core.prefersymlinkrefs core.preloadindex core.protecthfs
core.protectntfs core.quotepath core.repositoryformatversion core.safecrlf core.sharedrepository core.sparsecheckout core.sparsecheckoutcone
core.splitindex core.sshcommand core.symlinks core.trustctime core.unsetenvvars core.untrackedcache core.usereplacerefs core.warnambiguousrefs
core.whitespace core.worktree credential.<url>.* credential.helper credential.interactive credential.protectprotocol credential.sanitizeprompt
credential.usehttppath credential.username credentialcache.ignoresighup credentialstore.locktimeoutms diff.<driver>.binary diff.<driver>.cachetextconv
diff.<driver>.command diff.<driver>.textconv diff.<driver>.trustexitcode diff.<driver>.wordregex diff.<driver>.xfuncname diff.algorithm
diff.autorefreshindex diff.colormoved diff.colormovedws diff.context diff.dirstat diff.dstprefix diff.external diff.guitool diff.ignoresubmodules
diff.indentheuristic diff.interhunkcontext diff.mnemonicprefix diff.noprefix diff.orderfile diff.relative diff.renamelimit diff.renames diff.srcprefix
diff.statgraphwidth diff.statnamewidth diff.submodule diff.suppressblankempty diff.tool diff.trustexitcode diff.wordregex diff.wserrorhighlight
difftool.<tool>.cmd difftool.<tool>.path difftool.guidefault difftool.prompt difftool.trustexitcode extensions.* fastimport.unpacklimit feature.*
feature.experimental feature.manyfiles fetch.all fetch.bundlecreationtoken fetch.bundleuri fetch.followremotehead fetch.fsckobjects
fetch.negotiationalgorithm fetch.output fetch.parallel fetch.prune fetch.prunetags fetch.recursesubmodules fetch.showforcedupdates fetch.unpacklimit
fetch.writecommitgraph filter.<driver>.clean filter.<driver>.smudge format.attach format.cc format.commitlistformat format.coverfromdescription
format.coverletter format.encodeemailheaders format.filenamemaxlength format.forceinbodyfrom format.from format.headers format.mboxrd format.noprefix
format.notes format.numbered format.outputdirectory format.pretty format.signature format.signaturefile format.signoff format.subjectprefix
format.suffix format.thread format.to format.useautobase fsmonitor.allowremote fsmonitor.socketdir gc.<pattern>.reflogexpire
gc.<pattern>.reflogexpireunreachable gc.aggressivedepth gc.aggressivewindow gc.auto gc.autodetach gc.autopacklimit gc.bigpackthreshold gc.cruftpacks
gc.logexpiry gc.maxcruftsize gc.packrefs gc.pruneexpire gc.recentobjectshook gc.reflogexpire gc.reflogexpireunreachable gc.repackfilter
gc.repackfilterto gc.rerereresolved gc.rerereunresolved gc.worktreepruneexpire gc.writecommitgraph gitcvs.allbinary gitcvs.commitmsgannotation
gitcvs.dbdriver gitcvs.dbname gitcvs.dbpass gitcvs.dbtablenameprefix gitcvs.dbuser gitcvs.enabled gitcvs.logfile gitcvs.usecrlfattr gitweb.avatar
gitweb.blame gitweb.category gitweb.description gitweb.grep gitweb.highlight gitweb.owner gitweb.patches gitweb.pickaxe gitweb.remote_heads
gitweb.showsizes gitweb.snapshot gitweb.url gpg.<format>.program gpg.format gpg.mintrustlevel gpg.program gpg.ssh.allowedsignersfile
gpg.ssh.defaultkeycommand gpg.ssh.revocationfile grep.column grep.extendedregexp grep.fallbacktonoindex grep.fullname grep.linenumber grep.patterntype
grep.threads gui.blamehistoryctx gui.commitmsgwidth gui.copyblamethreshold gui.diffcontext gui.displayuntracked gui.encoding gui.fastcopyblame
gui.gcwarning gui.matchtrackingbranch gui.newbranchtemplate gui.pruneduringfetch gui.spellingdictionary gui.trustmtime guitool.<name>.argprompt
guitool.<name>.cmd guitool.<name>.confirm guitool.<name>.needsfile guitool.<name>.noconsole guitool.<name>.norescan guitool.<name>.prompt
guitool.<name>.revprompt guitool.<name>.revunmerged guitool.<name>.title hasconfig:remote.*.url help.autocorrect help.browser help.format
help.htmlpath hook.<event>.enabled hook.<event>.jobs hook.<friendly-name>.command hook.<friendly-name>.enabled hook.<friendly-name>.event
hook.<friendly-name>.parallel hook.jobs http.<url>.* http.cookiefile http.curloptresolve http.delegation http.emptyauth http.extraheader
http.followredirects http.keepalivecount http.keepaliveidle http.keepaliveinterval http.lowspeedlimit http.lowspeedtime http.maxrequests
http.maxretries http.maxretrytime http.minsessions http.noepsv http.pinnedpubkey http.postbuffer http.proactiveauth http.proxy http.proxyauthmethod
http.proxysslcainfo http.proxysslcert http.proxysslcertpasswordprotected http.proxysslkey http.retryafter http.savecookies http.schannelcheckrevoke
http.schannelusesslcainfo http.sslbackend http.sslcainfo http.sslcapath http.sslcert http.sslcertpasswordprotected http.sslcerttype http.sslcipherlist
http.sslkey http.sslkeytype http.ssltry http.sslverify http.sslversion http.useragent http.version i18n.commitencoding i18n.logoutputencoding
imap.authmethod imap.folder imap.host imap.pass imap.port imap.preformattedhtml imap.sslverify imap.tunnel imap.user include.path
includeif.<condition>.path index.maxpathlen index.recordendofindexentries index.recordoffsettable index.skiphash index.sparse index.threads
index.version init.defaultbranch init.defaultobjectformat init.defaultrefformat init.defaultsubmodulepathconfig init.templatedir instaweb.browser
instaweb.httpd instaweb.local instaweb.modulepath instaweb.port interactive.difffilter interactive.singlekey log.abbrevcommit log.date log.decorate
log.diffmerges log.excludedecoration log.follow log.graphcolors log.graphindent log.initialdecorationset log.mailmap log.showroot log.showsignature
lsrefs.unborn mailinfo.scissors mailmap.blob mailmap.file maintenance.<task>.enabled maintenance.<task>.schedule maintenance.auto
maintenance.autodetach maintenance.commit-graph.auto maintenance.geometric-repack.auto maintenance.geometric-repack.splitfactor
maintenance.incremental-repack.auto maintenance.loose-objects.auto maintenance.loose-objects.batchsize maintenance.reflog-expire.auto
maintenance.rerere-gc.auto maintenance.strategy maintenance.worktree-prune.auto man.<tool>.cmd man.<tool>.path man.viewer merge.<driver>.driver
merge.<driver>.name merge.<driver>.recursive merge.autostash merge.branchdesc merge.conflictstyle merge.defaulttoupstream merge.directoryrenames
merge.ff merge.guitool merge.log merge.renamelimit merge.renames merge.renormalize merge.stat merge.suppressdest merge.tool merge.verbosity
merge.verifysignatures mergetool.<tool>.cmd mergetool.<tool>.hideresolved mergetool.<tool>.path mergetool.<tool>.trustexitcode
mergetool.<variant>.layout mergetool.guidefault mergetool.hideresolved mergetool.keepbackup mergetool.keeptemporaries mergetool.meld.hasoutput
mergetool.meld.useautomerge mergetool.prompt mergetool.writetotemp notes.<name>.mergestrategy notes.displayref notes.mergestrategy
notes.rewrite.<command> notes.rewritemode notes.rewriteref pack.allowpackreuse pack.compression pack.deltacachelimit pack.deltacachesize pack.depth
pack.indexversion pack.island pack.islandcore pack.packsizelimit pack.preferbitmaptips pack.readreverseindex pack.threads
pack.usebitmapboundarytraversal pack.usebitmaps pack.usepathwalk pack.usesparse pack.window pack.windowmemory pack.writebitmaphashcache
pack.writebitmaplookuptable pack.writereverseindex pager.<cmd> pretty.<name> promisor.acceptfromserver promisor.acceptfromserverurl promisor.advertise
promisor.checkfields promisor.quiet promisor.sendfields promisor.storefields protocol.<name>.allow protocol.allow protocol.version pull.autostash
pull.ff pull.octopus pull.rebase pull.twohead push.autosetupremote push.default push.followtags push.gpgsign push.negotiate push.pushoption
push.recursesubmodules push.usebitmaps push.useforceifincludes rebase.abbreviatecommands rebase.autosquash rebase.autostash rebase.backend
rebase.forkpoint rebase.instructionformat rebase.maxlabellength rebase.missingcommitscheck rebase.rebasemerges rebase.reschedulefailedexec rebase.stat
rebase.updaterefs receive.advertiseatomic receive.advertisepushoptions receive.autogc receive.certnonceseed receive.certnonceslop
receive.denycurrentbranch receive.denydeletecurrent receive.denydeletes receive.denynonfastforwards receive.fsckobjects receive.hiderefs
receive.keepalive receive.maxinputsize receive.procreceiverefs receive.shallowupdate receive.unpacklimit receive.updateserverinfo reftable.blocksize
reftable.geometricfactor reftable.indexobjects reftable.locktimeout reftable.restartinterval remote.<name>.advertisedas remote.<name>.fetch
remote.<name>.followremotehead remote.<name>.mirror remote.<name>.negotiationinclude remote.<name>.negotiationrestrict
remote.<name>.partialclonefilter remote.<name>.promisor remote.<name>.proxy remote.<name>.proxyauthmethod remote.<name>.prune remote.<name>.prunetags
remote.<name>.push remote.<name>.pushurl remote.<name>.receivepack remote.<name>.serveroption remote.<name>.skipdefaultupdate
remote.<name>.skipfetchall remote.<name>.tagopt remote.<name>.uploadpack remote.<name>.url remote.<name>.vcs remote.pushdefault remotes.<group>
repack.cruftdepth repack.cruftthreads repack.cruftwindow repack.cruftwindowmemory repack.midxmustcontaincruft repack.midxnewlayerthreshold
repack.midxsplitfactor repack.packkeptobjects repack.updateserverinfo repack.usedeltabaseoffset repack.usedeltaislands repack.writebitmaps
replay.refaction rerere.autoupdate rerere.enabled revert.reference safe.barerepository safe.directory sendemail.<identity>.*
sendemail.<identity>.<config> sendemail.aliasesfile sendemail.aliasfiletype sendemail.annotate sendemail.bcc sendemail.cc sendemail.cccmd
sendemail.chainreplyto sendemail.confirm sendemail.envelopesender sendemail.forbidsendmailvariables sendemail.from sendemail.headercmd
sendemail.identity sendemail.imapsentfolder sendemail.mailmap sendemail.mailmap.blob sendemail.mailmap.file sendemail.multiedit sendemail.outlookidfix
sendemail.signedoffbycc sendemail.smtpbatchsize sendemail.smtpdomain sendemail.smtpencryption sendemail.smtppass sendemail.smtprelogindelay
sendemail.smtpserver sendemail.smtpserveroption sendemail.smtpserverport sendemail.smtpsslcertpath sendemail.smtpsslclientcert
sendemail.smtpsslclientkey sendemail.smtpuser sendemail.suppresscc sendemail.suppressfrom sendemail.thread sendemail.to sendemail.tocmd
sendemail.transferencoding sendemail.useimaponly sendemail.validate sendemail.xmailer sequence.editor showbranch.default sideband.<url>.*
sideband.allowcontrolcharacters sparse.expectfilesoutsideofpatterns splitindex.maxpercentchange splitindex.sharedindexexpire ssh.variant stash.index
stash.showincludeuntracked stash.showpatch stash.showstat status.aheadbehind status.branch status.comparebranches status.displaycommentprefix
status.relativepaths status.renamelimit status.renames status.short status.showstash status.showuntrackedfiles status.submodulesummary
submodule.<name>.active submodule.<name>.branch submodule.<name>.fetchrecursesubmodules submodule.<name>.gitdir submodule.<name>.ignore
submodule.<name>.update submodule.<name>.url submodule.active submodule.alternateerrorstrategy submodule.alternatelocation submodule.fetchjobs
submodule.propagatebranches submodule.recurse tag.forcesignannotated tag.gpgsign tag.sort tar.umask trace2.configparams trace2.destinationdebug
trace2.envvars trace2.eventbrief trace2.eventnesting trace2.eventtarget trace2.maxfiles trace2.normalbrief trace2.normaltarget trace2.perfbrief
trace2.perftarget trailer.<key-alias>.cmd trailer.<key-alias>.command trailer.<key-alias>.ifexists trailer.<key-alias>.ifmissing
trailer.<key-alias>.key trailer.<key-alias>.where trailer.ifexists trailer.ifmissing trailer.separators trailer.where transfer.advertiseobjectinfo
transfer.advertisesid transfer.bundleuri transfer.credentialsinurl transfer.fsckobjects transfer.hiderefs transfer.unpacklimit
uploadarchive.allowunreachable uploadpack.allowanysha1inwant uploadpack.allowfilter uploadpack.allowreachablesha1inwant uploadpack.allowrefinwant
uploadpack.allowtipsha1inwant uploadpack.hiderefs uploadpack.keepalive uploadpack.packobjectshook uploadpackfilter.<filter>.allow
uploadpackfilter.allow uploadpackfilter.tree.maxdepth url.<base>.insteadof url.<base>.pushinsteadof user.email user.name user.signingkey
user.useconfigonly versionsort.suffix web.browser worktree.guessremote worktree.userelativepaths
"""
# 名字後半是 git 自己列舉的訊息或顏色代號,每版都會多幾個,值只有顏色或開關
_GCN_GROUPS = r"(advice|color\.[a-z]+|fsck|receive\.fsck|fetch\.fsck)\.[^.]+"
# 名字看起來像「值是程式、或指到要執行的東西」
_GCN_RISKY = (r"cmd|command|program|helper|hook|pager|editor|tool|driver|exec|proxy|askpass|textconv|filter|clean|smudge|process|pack$|vcs$|url$|tunnel|"
              r"fsmonitor|external|script|shell|viewer|browser|httpd|\.path$|alias|server$|insteadof")


def _gcn_new(names):
    """git 報的設定名 → (沒看過的, 其中名字像會執行程式的)。"""
    seen = set(_GCN_SEEN.split())
    new = sorted({n.lower() for n in names} - seen)
    new = [n for n in new if not re.fullmatch(_GCN_GROUPS, n)]
    return new, [n for n in new if re.search(_GCN_RISKY, n)]


def t_git_config_names_reviewed():
    """這台的 git 有沒有我們沒看過的設定名:只是新的就提醒重看(印出來,線上另外寫進那一趟的摘要頁),名字像會執行程式的直接紅。
    翻紅釘:把清單裡任何一個帶 command 的名字拿掉 → 紅;判斷改成只提醒 → 紅。"""
    r = subprocess.run(["git", "help", "--config"], capture_output=True, text=True)
    names = [ln.strip() for ln in r.stdout.splitlines() if ln.strip() and " " not in ln.strip()]
    check("★前置★ 讀得到這台 git 的設定名", r.returncode == 0 and len(names) > 500, (r.returncode, len(names), r.stderr[-200:]))
    new, risky = _gcn_new(names)
    ver = subprocess.run(["git", "--version"], capture_output=True, text=True).stdout.strip()
    if new:
        say = f"提醒:{ver} 有 {len(new)} 個沒看過的設定名,照 test_git_config_names.py 開頭的說明看過再加進清單:{' '.join(new)}"
        print("  " + say)
        # 別支測試不寫線上的摘要頁,這支刻意寫:它是提醒、不判紅,只印在幾千行的測試輸出裡沒有人會看到
        if os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
                f.write(say + "\n")
    check("沒有「沒看過、名字又像會執行程式」的設定", risky == [], (ver, risky))
    check("判斷:新名字列出來,像會執行程式的另外挑出", _gcn_new(["core.newThing", "core.newCommand", "core.pager", "Core.Bare", "advice.x", "fsck.y"]) == (["core.newcommand", "core.newthing"], ["core.newcommand"]), "")
    known = """core.pager core.editor sequence.editor core.fsmonitor core.sshcommand core.gitproxy core.askpass core.hookspath core.alternaterefscommand
        diff.external diff.<driver>.command diff.<driver>.textconv merge.<driver>.driver filter.<driver>.clean filter.<driver>.smudge credential.helper gpg.program
        gpg.<format>.program gpg.ssh.defaultkeycommand hook.<friendly-name>.command interactive.difffilter mergetool.<tool>.cmd difftool.<tool>.cmd browser.<tool>.cmd
        man.<tool>.cmd remote.<name>.uploadpack remote.<name>.receivepack remote.<name>.vcs remote.<name>.url uploadpack.packobjectshook gc.recentobjectshook
        imap.tunnel instaweb.httpd""".split()
    unlisted = ["filter.<driver>.process", "tar.<format>.command"]      # git help --config 不列的(寫在別篇說明裡):這支看不到這種,換版時要另外翻文件
    miss = [n for n in known + unlisted if not re.search(_GCN_RISKY, n)]
    check("已知會執行程式的名字,「像不像」那條規則都認得", miss == [], miss)
    check("而且都在看過的清單裡", set(known) <= set(_GCN_SEEN.split()), sorted(set(known) - set(_GCN_SEEN.split())))
