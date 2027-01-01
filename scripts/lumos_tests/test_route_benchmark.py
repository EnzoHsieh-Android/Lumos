# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_route_benchmark:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821


# ═══ 從零專案考題(Systems/從零專案考題)═══
_RB_GROUPS = {
    "亂報的工具零分": ("t_cases_load_and_spread", "t_every_case_has_its_own_spot", "t_close_neighbours_do_not_claim_each_other",
                "t_shouting_tools_get_zero", "t_grade_needs_place_reason_and_silence_on_clean", "t_changed_lines",
                "t_judged_sentences_stay_judged"),
    "沒跑成不當成乾淨": ("t_segment_readers", "t_push_summary", "t_reviewer_never_counts_a_broken_answer_as_silence", "t_totals_always_carry_the_count",
                 "t_nothing_waits_forever", "t_two_unlike_runs_are_named", "t_only_asked_is_not_caught", "t_report_says_what_is_missing",
                 "t_measure_compares_like_with_like", "t_interrupted_review_stops_paying", "t_one_broken_review_stops_the_rest", "t_every_review_lands_in_its_own_cell",
                 "t_closing_the_terminal_stops_everything", "t_stopping_catches_late_starters"),
    "證明過期就不給分": ("t_stale_proof_is_refused", "t_bad_case_files_are_refused", "t_proof_catches_fake_cases", "t_public_run_is_guarded", "t_proving_leaves_no_daemon"),
    "保留題不外流": ("t_holdout_stays_out_of_the_repo", "t_holdout_run_leaks_nothing_and_leaves_a_record", "t_holdout_trouble_never_shows_the_cause", "t_sealing_never_loses_the_old_set", "t_sealing_knows_the_repo_by_folder", "t_sealing_write_trouble_keeps_the_old_set", "t_reviewer_leaves_no_transcript"),
    "差一點點寫分不出": ("t_small_gaps_are_called_a_tie",),
}


def _rb_run(*names):
    _need_src("governance/eval/route-benchmark/selftest.py")
    return subprocess.run([sys.executable, "-B", "governance/eval/route-benchmark/selftest.py", *names],
                          cwd=Path(GRAPHCTL).resolve().parent.parent, capture_output=True, text=True, timeout=120, check=False)


def _rb_check(group):
    r = _rb_run(*_RB_GROUPS[group])
    check(f"從零專案考題:{group}", r.returncode == 0 and "ok t_" in r.stdout and "FAIL" not in r.stdout, (r.stdout + r.stderr)[-3000:])


def t_route_benchmark_shouting_scores_zero():
    _rb_check("亂報的工具零分")


def t_route_benchmark_broken_is_not_clean():
    _rb_check("沒跑成不當成乾淨")


def t_route_benchmark_stale_proof_refused():
    _rb_check("證明過期就不給分")


def t_route_benchmark_holdout_stays_sealed():
    _rb_check("保留題不外流")


def t_route_benchmark_small_gap_is_a_tie():
    _rb_check("差一點點寫分不出")
    listed = set(_rb_run("--list").stdout.split())
    check("從零專案考題:每支自測都有人跑", listed == {n for g in _RB_GROUPS.values() for n in g}, listed)
