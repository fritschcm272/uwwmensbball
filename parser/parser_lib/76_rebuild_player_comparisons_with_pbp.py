# 76_rebuild_player_comparisons_with_pbp.py -- code for the notebook section "Rebuild player comparisons now that the upcoming opponent's stats are PBP-derived --------"
# Runs inside the notebook via run_section("76_rebuild_player_comparisons_with_pbp"); its settings are in that notebook cell.

# --- Rebuild player comparisons now that the upcoming opponent's stats are PBP-derived ----------------------
# CONFIRMED BUG (fixed here): the comparison cell near the top of this notebook runs BEFORE the override a
# few cells up, which replaces the upcoming opponent's player_profiles stats with PBP-derived per-game
# aggregates. Order matters more than it looks:
#
#   - A scouted starter has PTS/REB/AST in the PDF, so his comparison had stat evidence either way.
#   - A bench player who was never written up has NO PDF season stats. At comparison time his stat columns
#     were empty, stat_similarity came back None, and his "comparable player" was decided by position,
#     height and role alone -- a size guess wearing the same score as a real match. Observed directly: an
#     un-scouted bench player scored 5.17 against a fully-scouted starter's 5.25.
#   - The PBP override then fills exactly those missing numbers, from the opponent's own prior games...
#     several cells too late for anyone to use them.
#
# Re-running the same function here, unchanged, with the now-populated player_profiles gives bench players
# real production evidence. Nothing else about the algorithm changes, and the earlier run stays where it is
# so its output can still be inspected above.
if target_opponent is None or not previous_opponents:
    print("No comparison target or no previously-scouted opponent -- leaving the earlier comparisons as they are.")
else:
    _pre_rebuild = best_matches.copy() if isinstance(best_matches, pd.DataFrame) else pd.DataFrame()

    # CONFIRMED BUG (fixed 12/6, the Alma brief: Dudas, a 6-8 center, "plays like" a guard; Rodich, a guard, like a center;
    # every Alma player listed as "Bench"). With no scouting report on file, the upcoming opponent's players had no position,
    # no height and role "Bench", so the match was made on stats alone. They now take position and height from the team's
    # own roster page (uww_live_rosters) and Starter / Bench from the box scores (started half their games or more).
    try:
        _cmp_k = lambda s: re.sub(r"[^a-z]", "", str(s).lower())          # noqa: E731
        _cmp_lr = globals().get("live_rosters")
        _cmp_m = player_profiles["opponent"] == upcoming_opponent_short
        _cmp_fill = 0
        if isinstance(_cmp_lr, pd.DataFrame) and not _cmp_lr.empty and {"name", "position", "height"} <= set(_cmp_lr.columns):
            _cmp_w = str(upcoming_opponent_short).split()[0].lower()
            _cmp_ros = _cmp_lr[_cmp_lr["team"].astype(str).str.lower().str.contains(_cmp_w, regex=False)]
            _cmp_by = {_cmp_k(r_["name"]): r_ for _, r_ in _cmp_ros.iterrows()}
            for _ci in player_profiles.index[_cmp_m]:
                _r = _cmp_by.get(_cmp_k(player_profiles.at[_ci, "name"]))
                if _r is None:
                    continue
                if not str(player_profiles.at[_ci, "position"] or "").strip() or str(player_profiles.at[_ci, "position"]) == "nan":
                    player_profiles.at[_ci, "position"] = _r["position"]
                    player_profiles.at[_ci, "position_group"] = normalize_position(_r["position"])
                    _cmp_fill += 1
                if pd.isna(pd.to_numeric(player_profiles.at[_ci, "height_inches"], errors="coerce")) and str(_r["height"]).strip():
                    player_profiles.at[_ci, "height"] = _r["height"]
                    player_profiles.at[_ci, "height_inches"] = parse_height_inches(_r["height"])
        _cmp_box = globals().get("pbp_box_score_upcoming")
        if isinstance(_cmp_box, pd.DataFrame) and not _cmp_box.empty and {"player", "started", "team"} <= set(_cmp_box.columns):
            _cmp_bx = _cmp_box[_cmp_box["team"].astype(str) == str(upcoming_opponent_short)]
            _cmp_g = _cmp_bx.assign(_s=_cmp_bx["started"].astype(bool)).groupby(_cmp_bx["player"].map(_cmp_k))["_s"]
            _cmp_st = _cmp_g.mean()
            # (12/6, "I also have 6 starters listed") five starters at most: the most starts, then the highest share
            _cmp_five = set(pd.DataFrame({"m": _cmp_st, "n": _cmp_g.sum()})[lambda x: x["m"] >= 0.5]
                            .sort_values(["n", "m"], ascending=False).head(5).index)
            for _ci in player_profiles.index[_cmp_m]:
                _sv = _cmp_st.get(_cmp_k(player_profiles.at[_ci, "name"]))
                if _sv is not None and not bool(player_profiles.at[_ci, "has_scouting_report"]):
                    player_profiles.at[_ci, "role"] = "Starter" if _cmp_k(player_profiles.at[_ci, "name"]) in _cmp_five else "Bench"
        print(f"  Comparisons: {_cmp_fill} {upcoming_opponent_short} player(s) given a position and height from their roster page")
    except Exception as _cmp_e:
        print(f"  Comparisons: roster positions not filled in ({type(_cmp_e).__name__}: {_cmp_e})")

    _rebuilt = build_player_comparison_artifacts(
        schedule=schedule,
        scout_reports=scout_reports,
        player_profiles=player_profiles,   # now carries PBP-derived stats for the upcoming opponent
        cache_path=os.path.join(OUTPUT_DIR, "_cache", "llm_player_comparison_cache.jsonl"),
        use_llm=False,   # the LLM pass compares scouting NOTES, which the override didn't touch -- rerunning
                         # it would spend calls to reproduce the same answers. The earlier LLM artifacts are
                         # left untouched in the globals from the first run.
        upcoming_opponent=upcoming_opponent_short,
        last_season_dir=globals().get("LAST_SEASON_DATA_DIR"), last_season_label=globals().get("LAST_SEASON"),
    )
    _new_best = _rebuilt["best_matches"]

    if _new_best.empty:
        print("Rebuild produced no comparisons -- keeping the earlier result rather than exporting an empty table.")
    else:
        best_matches = _new_best
        player_similarity = _rebuilt["player_similarity"]

        _gained = _stat_backed = 0
        if not _pre_rebuild.empty and "stat_similarity" in _pre_rebuild.columns:
            _before = _pre_rebuild.set_index("target_player")["stat_similarity"].to_dict()
            for _, _r in best_matches.iterrows():
                _was = _before.get(_r["target_player"])
                if pd.isna(_was) and pd.notna(_r.get("stat_similarity")):
                    _gained += 1
        _stat_backed = int(best_matches["stat_similarity"].notna().sum())

        print(f"Rebuilt player comparisons for {target_opponent} using PBP-derived stats.")
        print(f"  {_stat_backed} of {len(best_matches)} comparisons now have stat evidence "
              f"({_gained} gained it in this rebuild -- those were size-and-position guesses before).")

        _weak = best_matches[best_matches["evidence_coverage"] < 0.7]
        if not _weak.empty:
            print(f"\n  Still thin ({len(_weak)}) -- the app labels these so they aren't read as real matches:")
            for _, _r in _weak.iterrows():
                print(f"    {_r['target_player']} -> {_r['compared_player']} "
                      f"({_r['evidence_coverage']:.0%} evidence) -- {_r['comparison_method']}")

        print("\n  Comparisons for players with no scouting-report entry:")
        _unscouted = best_matches[~best_matches["target_has_scouting_report"].fillna(True)]
        if _unscouted.empty:
            print("    (none -- every rostered player has a scouting-report entry)")
        else:
            for _, _r in _unscouted.iterrows():
                print(f"    {_r['target_player']} -> {_r['compared_player']} of {_r['compared_opponent']} "
                      f"(score {_r['similarity_score']}, {_r['evidence_coverage']:.0%} evidence)")
