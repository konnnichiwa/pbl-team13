# トレーサビリティ表: AIかくれんぼ

- バージョン: v0.4
- 作成日: 2026-12-02（最終更新: 2026-12-14）
- 対応: requirements.md v1.3 / design.md v0.4 / tasks.md v0.9

| REQ / NFR | AC | DES | タスク | 担当者 | テスト関数 / 手動テストNo | 変更要求 |
|-----------|----|-----|--------|--------|---------------------------|----------|
| REQ-001 | AC-001-1 | DES-002 | T-010, T-011 | 横山 | `test_req_001_list_backgrounds_sorted_supported_extensions` | — |
| REQ-001 | AC-001-2 | DES-003 | T-010, T-011 | 横山 | `test_req_001_load_background_missing_and_invalid_files` | — |
| REQ-001 | AC-001-3 | DES-002 | T-010, T-011 | 横山 | `test_req_001_list_backgrounds_empty_and_missing_directory` | — |
| REQ-001 | — | DES-003 | T-010, T-011 | 横山 | `test_req_001_load_background_converts_grayscale_to_bgr`, `test_req_001_load_background_drops_alpha` | — |
| NFR-001 | — | DES-003 | T-010, T-011 | 横山 | `test_req_001_load_background_supports_japanese_path` | — |
| NFR-004 | AC-001-2 | DES-001, DES-003 | T-010, T-011 | 横山 | `test_req_001_load_background_missing_and_invalid_files`（例外の内容を確認） | — |
| NFR-004 | AC-001-3 | DES-002 | T-010, T-011 | 横山 | `test_req_001_list_backgrounds_empty_and_missing_directory`（空結果を確認） | — |
| NFR-004 | AC-002-2 | DES-004 | T-012, T-013 | 横山 | `test_req_002_load_objects_empty_directory_returns_empty_results`（空結果を確認） | — |
| REQ-002 | — | DES-004 | T-012, T-013 | 横山 | `test_req_002_load_objects_accepts_only_valid_bgra_pngs` | — |
| NFR-004 | — | DES-004 | T-012, T-013 | 横山 | `test_req_002_load_objects_accepts_only_valid_bgra_pngs`（失敗ファイル名を返す） | — |
| REQ-011 | AC-011-1 | DES-005 | T-012, T-013 | 横山 | `test_req_011_encode_png_round_trip_preserves_pixels_and_dimensions` | — |
| REQ-011 | — | DES-005 | T-012, T-013 | 横山 | `test_req_011_encode_png_rejects_invalid_shape_or_dtype` | — |
| REQ-003 | AC-003-1 | DES-009, DES-012 | T-020〜T-023 | 横山 | `test_req_003_composite_rejects_object_outside_background`, `test_req_003_choose_position_always_fits_within_background`, `test_req_003_choose_position_exact_fit_returns_origin`, `test_req_003_choose_position_rejects_object_larger_than_background` | — |
| REQ-003 | AC-003-2, AC-003-3 | DES-012 | T-020, T-021 | 横山 | `test_req_003_composite_preserves_transparency_bbox_and_background` | — |
| REQ-003 | AC-003-4 | DES-008 | T-022, T-023 | 横山 | `test_req_003_fit_to_background_shrinks_preserving_aspect_ratio`, `test_req_003_fit_to_background_keeps_fitting_object_as_copy` | — |
| NFR-003 | — | DES-009 | T-022, T-023 | 横山 | `test_req_003_choose_position_same_seed_is_reproducible` | — |
| REQ-005 | AC-005-1, AC-005-2 | DES-006 | T-020, T-021 | 横山 | `test_req_005_rect_contains_inclusive_pixel_boundaries` | — |
| REQ-007 | AC-007-1 | DES-007 | T-024, T-025 | 横山 | `test_req_007_transform_object_scales_dimensions_within_one_pixel` | — |
| REQ-007 | AC-007-2 | DES-007 | T-024, T-025 | 横山 | `test_req_007_transform_object_rotation_expands_canvas_without_clipping` | — |
| REQ-007 | AC-007-3 | DES-007 | T-024, T-025 | 横山 | `test_req_007_transform_object_shifts_saturated_hue_and_preserves_alpha`, `test_req_007_transform_object_zero_hue_shift_keeps_colors` | — |
| REQ-007 | AC-007-4 | DES-007 | T-024, T-025 | 横山 | `test_req_007_transform_object_keeps_opaque_shape_connected` | — |
| REQ-007 | — | DES-007 | T-024, T-025 | 横山 | `test_req_007_transform_object_rejects_non_positive_scale` | — |
| REQ-013 | AC-013-1 | DES-010 | T-026, T-027 | 横山 | `test_req_013_surrounding_color_returns_uniform_background_color` | — |
| REQ-013 | AC-013-2 | DES-010 | T-026, T-027 | 横山 | `test_req_013_surrounding_color_excludes_rectangle_pixels` | — |
| REQ-013 | — | DES-010 | T-026, T-027 | 横山 | `test_req_013_surrounding_color_uses_median_of_surrounding_band`, `test_req_013_surrounding_color_handles_rectangle_at_image_edge`, `test_req_013_surrounding_color_uses_rectangle_when_band_is_empty` | — |
| REQ-014 | AC-014-2 | DES-011 | T-026, T-027 | 横山 | `test_req_014_apply_chameleon_alpha_zero_preserves_pixels`, `test_req_014_apply_chameleon_alpha_one_uses_background_and_preserves_alpha` | — |
| REQ-014 | AC-014-3 | DES-011, DES-013 | T-026, T-027 | 横山 | `test_req_014_apply_chameleon_moves_mean_toward_background`, `test_req_014_mean_color_averages_non_transparent_bgr_pixels` | — |
| REQ-014 | AC-014-4 | DES-011 | T-026, T-027 | 横山 | `test_req_014_apply_chameleon_alpha_one_uses_background_and_preserves_alpha` | — |
| REQ-014 | — | DES-011 | T-026, T-027 | 横山 | `test_req_014_apply_chameleon_rejects_alpha_outside_unit_interval` | — |
| REQ-009, REQ-014 | — | DES-013 | T-026, T-027 | 横山 | `test_req_014_mean_color_averages_non_transparent_bgr_pixels`, `test_req_014_mean_color_rejects_fully_transparent_object` | — |

| REQ-009 | AC-009-1, AC-009-2, AC-009-4 | DES-014, DES-015 | T-030, T-031 | 笠松 | `test_req_009_color_hint_keeps_pixels_matching_target_color`, `test_req_009_color_hint_turns_distant_colors_black`, `test_req_009_color_hint_preserves_image_dimensions_and_dtype`, `test_req_009_color_hint_does_not_draw_answer_location_marker`, `test_req_009_color_hint_does_not_add_answer_marker`, `test_req_009_color_hint_rejects_non_bgr_image_shapes` | — |
| REQ-009 | AC-009-3, AC-009-4 | DES-016 | T-032, T-033 | 笠松 | `test_req_009_contour_hint_keeps_search_height_and_adds_sample_width`, `test_req_009_contour_hint_solid_search_has_black_edge_area` | — |
| REQ-009 | AC-009-2 | DES-014 | T-072, T-073 | 笠松 | `test_req_009_hint_color_tolerance_is_70` | CR-001 |
| REQ-009 | AC-009-3 | DES-016 | T-072, T-073 | 笠松 | `test_req_009_contour_hint_keeps_sample_aspect_ratio`, `test_req_009_contour_hint_square_sample_outline_stays_square` | CR-001 |
| REQ-009 | AC-009-2 | DES-021 | T-070, T-071 | 横山 | `test_req_009_dominant_color_single_color_object`, `test_req_009_dominant_color_picks_majority_not_average`, `test_req_009_dominant_color_ignores_dark_outline`, `test_req_009_dominant_color_ignores_semi_transparent_edge`, `test_req_009_dominant_color_averages_within_the_majority_bin`, `test_req_009_dominant_color_tie_is_deterministic`, `test_req_009_dominant_color_rejects_invalid_object` | CR-001 |
| REQ-008 | AC-008-1 | DES-017 | T-040, T-041 | 佐久間 | `test_req_008_ac_008_1_values_within_table_range`, `test_req_008_ac_008_1_values_are_random_within_range`, `test_req_008_difficulty_enum_values`, `test_req_008_table_has_all_difficulties`, `test_req_008_returns_transform_params` | — |
| REQ-014 | AC-014-1 | DES-017 | T-040, T-041 | 佐久間 | `test_req_014_ac_014_1_chameleon_off_alpha_is_zero`, `test_req_014_chameleon_on_alpha_matches_table` | — |
| NFR-003 | — | DES-017 | T-040, T-041 | 佐久間 | `test_req_008_same_seed_gives_same_values` | — |
| REQ-004 | AC-004-1 | DES-018 | T-042, T-043 | 佐久間 | `test_req_004_ac_004_1_sample_is_untransformed_object`, `test_req_004_sample_is_a_copy` / M-05 | — |
| REQ-003 | AC-003-1, AC-003-4 | DES-018 | T-042, T-043 | 佐久間 | `test_req_003_answer_rect_inside_background`, `test_req_003_ac_003_4_large_object_fits_inside_background`, `test_req_003_object_is_drawn_inside_answer_rect`, `test_req_003_round_keeps_name_and_params` | — |
| NFR-003 | — | DES-018, DES-019 | T-042〜T-045 | 佐久間 | `test_nfr_003_same_seed_gives_same_round`, `test_nfr_003_same_seed_gives_same_game` | — |
| REQ-006 | AC-006-3 | DES-018 | T-042, T-043 | 佐久間 | `test_req_006_ac_006_3_background_is_not_modified`, `test_req_006_ac_006_3_previous_object_does_not_remain` | — |
| REQ-014 | AC-014-3 | DES-018 | T-042, T-043 | 佐久間 | `test_req_014_chameleon_makes_target_color_closer_to_surrounding`, `test_req_014_target_color_is_object_mean_color_without_chameleon` | — |
| REQ-009 | AC-009-2 | DES-018, DES-021 | T-074, T-075 | 佐久間 | `test_req_009_target_color_is_dominant_not_average`, `test_req_009_target_color_matches_dominant_color_of_transformed_object` | CR-001 |
| REQ-002 | AC-002-1, AC-002-2 | DES-019 | T-044, T-045 | 佐久間 | `test_req_002_ac_002_1_first_round_uses_object_from_library`, `test_req_002_ac_002_2_empty_objects_raises`, `test_req_002_invalid_background_raises` / M-04 | — |
| REQ-005 | AC-005-1, AC-005-2 | DES-019 | T-044, T-045 | 佐久間 | `test_req_005_ac_005_1_correct_answer`, `test_req_005_ac_005_1_rect_boundary_is_correct`, `test_req_005_ac_005_2_wrong_answer` / M-07, M-08 | — |
| REQ-006 | AC-006-1, AC-006-2 | DES-019 | T-044, T-045 | 佐久間 | `test_req_005_ac_005_1_correct_answer`, `test_req_006_ac_006_2_next_object_differs`, `test_req_006_single_object_can_repeat` / M-07 | — |
| REQ-008 | AC-008-2 | DES-019 | T-044, T-045 | 佐久間 | `test_req_008_ac_008_2_default_difficulty_is_normal` | — |
| REQ-010 | AC-010-1, AC-010-2 | DES-019 | T-044〜T-047 | 佐久間 | `test_req_010_initial_stats_are_zero`, `test_req_010_ac_010_1_elapsed_seconds_follow_clock`, `test_req_010_ac_010_2_hint_count_accumulates_and_round_stays`, `test_req_010_hint_count_kept_after_correct_answer_and_cleared_by_reset` / M-06 | — |
| REQ-012 | AC-012-1 | DES-019 | T-044, T-045 | 佐久間 | `test_req_012_ac_012_1_reset_clears_stats_and_makes_new_round` / M-12 | — |
| REQ-009 | AC-009-1, AC-009-3 | DES-019 | T-046, T-047 | 佐久間 | `test_req_009_ac_009_1_color_hint`, `test_req_009_ac_009_3_contour_hint` / M-09 | — |
| REQ-008, REQ-014 | AC-008-1, AC-014-1 | DES-019 | T-046, T-047 | 佐久間 | `test_req_008_set_difficulty_applies_from_next_round`, `test_req_014_set_chameleon_applies_from_next_round`, `test_req_008_settings_also_apply_after_reset` / M-11 | — |
| REQ-005 | AC-005-3 | DES-018 | T-002, T-060 | 佐久間 | `test_req_005_ac_005_3_judgement_on_20_pairs`（5通り × 20組） | — |
| REQ-009 | AC-009-2 | DES-015, DES-018, DES-021 | T-002, T-060 | 佐久間 | `test_req_009_ac_009_2_color_hint_keeps_object_on_20_pairs`（5通り × 20組） | CR-001 |
| REQ-001 | AC-001-1, AC-001-2, AC-001-3 | DES-020 | T-051 | 佐久間 | M-01, M-02, M-03 | — |
| REQ-005 | — | DES-020 | T-050, T-053 | 佐久間 | M-07, M-08（クリックでの指定. D-05） | — |
| REQ-011 | AC-011-1, AC-011-2 | DES-005, DES-020 | T-055 | 佐久間 | M-10 | — |
| NFR-001 | — | 全 DES | T-062 | 全員 | Windows / macOS での `python -m pytest` と起動（未実施） | — |
| NFR-002 | — | DES-007〜DES-016 | T-063 | 全員 | M-13 | — |
| NFR-004 | AC-001-2, AC-001-3, AC-002-2 | DES-020 | T-051 | 佐久間 | M-02, M-03, M-04（画面で異常終了しないことを確認） | — |

| REQ-015 | AC-015-1 | DES-019, DES-022 | T-080, T-081 | 佐久間 | `test_req_015_clear_goal_is_10`, `test_req_015_ac_015_1_cleared_at_goal`, `test_req_015_ac_015_1_no_new_round_after_clear` / M-16 | CR-002 |
| REQ-015 | AC-015-2 | DES-019 | T-080, T-081 | 佐久間 | `test_req_015_ac_015_2_answer_after_clear_changes_nothing`, `test_req_015_ac_015_2_hint_after_clear_raises` / M-16 | CR-002 |
| REQ-015 | AC-015-3 | DES-019 | T-080, T-081 | 佐久間 | `test_req_015_ac_015_3_reset_after_clear_starts_new_game` / M-16 | CR-002 |
| REQ-010 | AC-010-1 | DES-019, DES-020 | T-080, T-081, T-083 | 佐久間 | `test_req_010_ac_010_1_elapsed_stops_after_clear` / M-06（1秒ごとの更新） | CR-002 |
| REQ-015 | AC-015-1, AC-015-3 | DES-020 | T-084 | 佐久間 | M-16（⑮ クリア画面） | CR-002 |
| REQ-005 | AC-005-1, AC-005-2 | DES-020, D-06 | T-082 | 佐久間 | M-07, M-08, M-14（表示の大きさを変えても判定がずれない. 吹き出し・全画面ボタンなし） | CR-002 |
| REQ-009, REQ-014 | — | DES-020 | T-083 | 佐久間 | M-15（⑬遊び方, ③⑨の説明, ⑪の配置） | CR-002 |

| REQ-008, REQ-016 | — | DES-017 | T-090, T-091 | 佐久間 | `test_req_016_distractor_count_matches_table`, `test_req_016_params_remember_difficulty`, `test_req_016_transform_params_defaults` | CR-003 |
| REQ-016 | AC-016-1 | DES-018, DES-019 | T-092〜T-095 | 佐久間 | `test_req_016_ac_016_1_distractor_count`, `test_req_016_ac_016_1_no_distractor_images`, `test_req_016_game_adds_distractors_from_other_images`, `test_req_016_single_image_library_has_no_distractors` / M-17 | CR-003 |
| REQ-016 | AC-016-2 | DES-018, DES-019 | T-092〜T-095 | 佐久間 | `test_req_016_ac_016_2_target_image_is_not_used_as_distractor`, `test_req_016_game_adds_distractors_from_other_images` / M-17 | CR-003 |
| REQ-016 | AC-016-3 | DES-018, DES-023 | T-092, T-093 | 佐久間 | `test_req_016_ac_016_3_hidden_ratio_at_most_30_percent` | CR-003 |
| REQ-016 | AC-016-4 | DES-018 | T-092, T-093 | 佐久間 | `test_req_016_ac_016_4_distractors_inside_background` | CR-003 |
| REQ-016 | AC-016-5 | DES-018 | T-092, T-093 | 佐久間 | `test_req_016_ac_016_5_same_seed_same_layout` | CR-003 |
| REQ-005 | AC-005-1, AC-005-2 | DES-018, DES-019, DES-023 | T-092〜T-095 | 佐久間 | `test_req_005_visible_mask_shows_target_and_hidden_part_is_covered`, `test_req_005_answer_mask_is_visible_mask_widened_by_6px`, `test_req_005_ac_005_1_shape_boundary_is_correct`, `test_req_005_ac_005_2_rect_corner_outside_shape_is_wrong`, `test_req_005_ac_005_2_click_on_distractor_is_wrong` / M-17 | CR-003 |
| REQ-005, REQ-009 | AC-005-3, AC-009-2 | DES-018 | T-094 | 佐久間 | `test_req_005_ac_005_3_judgement_on_20_pairs`, `test_req_009_ac_009_2_color_hint_keeps_object_on_20_pairs`（v1.3: 邪魔画像あり, 形で判定） | CR-003 |

## 抜け・食い違いの確認
- 対応するテストがない AC: NFR-004のAC-001-2, AC-001-3, AC-002-2について, 本表のテストはassets.pyの単体動作のみを確認し, 画面表示・異常終了防止までは検証しない. 他担当範囲のACは未評価.
- NFR-004 の画面での確認: M-02〜M-04 で確認した（Linux の自動ブラウザ. 2026-12-08）. Windows / macOS は未実施.
- NFR-002（M-13）: CR-003 の後, この作業環境（CPU 2 つ）では画面での色ヒントの表示が最大 3.85 秒になった回があった. 処理そのものは 0.2 秒以内で, 変更前でも同じくらいぶれるため, 実機での確認が必要（2026-12-14）
- どの REQ にも対応しないテスト・公開関数: 担当範囲では確認なし.
- **テストが実行されていない**: tests/test_hints.py に同じ名前のテスト関数が2組ある（`test_req_009_color_hint_keeps_pixels_matching_target_color`, `test_req_009_color_hint_preserves_image_dimensions_and_dtype`）. Python では後の定義が前の定義を上書きするため, 先に書いた2つは実行されない. 名前を変える必要がある（hints.py の担当. 2026-12-08 発見）
- **import の書き方の不一致**: tests/test_hints.py は `import app.hints`, 他のテストは `import hints`（pytest.ini の `pythonpath = app`）. どちらも動くが, 同じモジュールが別の名前で2回読み込まれる
- 仕様と実装が食い違っている可能性がある箇所: 担当範囲では確認なし. 他担当範囲は未評価.

## 変更履歴
| バージョン | 日付 | 変更内容 |
|------------|------|----------|
| v0.1 | 2026-12-02 | T-010〜T-013, T-020〜T-027 のトレーサビリティを記載 |
| v0.2 | 2026-12-08 | T-030〜T-055, T-060, CR-001（T-070〜T-075）, 手動テスト M-01〜M-13 の対応を追記. 抜け・食い違いを追記 |
| v0.3 | 2026-12-14 | CR-002（T-080〜T-084, REQ-015, M-14〜M-16）の対応を追記 |
| v0.4 | 2026-12-14 | CR-003（T-090〜T-095, REQ-016, M-17）の対応を追記. M-13 の注意を追記 |
