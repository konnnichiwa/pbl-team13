# トレーサビリティ表: AIかくれんぼ

- バージョン: v0.1
- 作成日: 2026-12-02
- 対応: requirements.md v1.0 / design.md v0.1 / tasks.md v0.3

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

## 抜け・食い違いの確認
- 対応するテストがない AC: NFR-004のAC-001-2, AC-001-3, AC-002-2について, 本表のテストはassets.pyの単体動作のみを確認し, 画面表示・異常終了防止までは検証しない. 他担当範囲のACは未評価.
- どの REQ にも対応しないテスト・公開関数: 担当範囲では確認なし.
- 仕様と実装が食い違っている可能性がある箇所: 担当範囲では確認なし. 他担当範囲は未評価.

## 変更履歴
| バージョン | 日付 | 変更内容 |
|------------|------|----------|
| v0.1 | 2026-12-02 | T-010〜T-013, T-020〜T-027 のトレーサビリティを記載 |
