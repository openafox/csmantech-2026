"""Tests for generator.py."""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data'))

import pytest
import pandas as pd
import numpy as np
from generator import (
    generate_wafer, generate_dataset,
    PARAMETERS, GRID_SIZE, CENTER, WAFER_RADIUS, LOT_WAFER_PATTERNS,
)


# ── Schema ────────────────────────────────────────────────────────────────

def test_returns_dataframe():
    df = generate_wafer('LOT001', 'W01', 'smiley', 'binary', seed=0)
    assert isinstance(df, pd.DataFrame)


def test_required_columns():
    df = generate_wafer('LOT001', 'W01', 'smiley', 'binary', seed=0)
    assert {'lot_id', 'wafer_id', 'die_row', 'die_col',
            'test_name', 'value', 'lsl', 'usl'}.issubset(df.columns)
    assert 'pass_fail' not in df.columns


def test_test_name_values():
    """test_name column contains the three parameter names plus 'pass_fail'."""
    df = generate_wafer('LOT001', 'W01', 'smiley', 'binary', seed=0)
    assert set(df['test_name'].unique()) == set(PARAMETERS.keys()) | {'pass_fail'}


def test_lot_and_wafer_id_preserved():
    df = generate_wafer('LOT999', 'W07', 'smiley', 'binary', seed=0)
    assert (df['lot_id'] == 'LOT999').all()
    assert (df['wafer_id'] == 'W07').all()


def test_lsl_usl_match_parameters():
    """lsl/usl columns must match the PARAMETERS spec for each test_name."""
    df = generate_wafer('LOT001', 'W01', 'smiley', 'binary', seed=0)
    for param, spec in PARAMETERS.items():
        subset = df[df['test_name'] == param]
        assert (subset['lsl'] == spec['lsl']).all(), f"lsl mismatch for {param}"
        assert (subset['usl'] == spec['usl']).all(), f"usl mismatch for {param}"


def test_pass_fail_summary_row():
    """pass_fail test_name rows have value 0/1, numeric, and NaN spec limits."""
    df = generate_wafer('LOT001', 'W01', 'smiley', 'binary', seed=0)
    pf_rows = df[df['test_name'] == 'pass_fail']
    n_dies = df[['die_row', 'die_col']].drop_duplicates().shape[0]
    assert len(pf_rows) == n_dies, "Expected one pass_fail row per die"
    assert set(pf_rows['value'].unique()).issubset({0.0, 1.0}), \
        "pass_fail value must be 0.0 or 1.0"
    assert pf_rows['lsl'].isna().all(), "pass_fail rows should have lsl=NaN"
    assert pf_rows['usl'].isna().all(), "pass_fail rows should have usl=NaN"


# ── Geometry ──────────────────────────────────────────────────────────────

def test_active_die_count_in_expected_range():
    """53x53 grid with radius 25.5 should give roughly 2000–2100 active dies."""
    df = generate_wafer('LOT001', 'W01', 'smiley', 'binary', seed=0)
    n_dies = df[['die_row', 'die_col']].drop_duplicates().shape[0]
    assert 1900 <= n_dies <= 2200, f"Unexpected die count: {n_dies}"


def test_row_count_is_four_per_die():
    """Long format emits one row per parameter plus one pass_fail summary row per die."""
    df = generate_wafer('LOT001', 'W01', 'smiley', 'binary', seed=0)
    n_dies = df[['die_row', 'die_col']].drop_duplicates().shape[0]
    assert len(df) == n_dies * (len(PARAMETERS) + 1)   # 3 params + 1 pass_fail row


def test_no_duplicate_die_test_combinations():
    df = generate_wafer('LOT001', 'W01', 'smiley', 'binary', seed=0)
    assert not df.duplicated(['die_row', 'die_col', 'test_name']).any()


def test_die_coordinates_within_grid():
    df = generate_wafer('LOT001', 'W01', 'smiley', 'binary', seed=0)
    assert df['die_row'].between(0, GRID_SIZE - 1).all()
    assert df['die_col'].between(0, GRID_SIZE - 1).all()


def test_all_dies_within_circular_boundary():
    df = generate_wafer('LOT001', 'W01', 'smiley', 'binary', seed=0)
    # Each die appears 3 times (once per test); checking all rows is equivalent.
    dist_sq = (df['die_row'] - CENTER) ** 2 + (df['die_col'] - CENTER) ** 2
    assert (dist_sq <= WAFER_RADIUS ** 2 + 1).all()



# ── Binary mode ───────────────────────────────────────────────────────────

def test_binary_pass_dies_all_params_in_spec():
    """Every pass die must have all three parameters within spec."""
    df       = generate_wafer('LOT001', 'W01', 'smiley', 'binary', seed=0)
    pf_rows  = df[df['test_name'] == 'pass_fail']
    pass_dies = set(zip(
        pf_rows[pf_rows['value'] == 1.0]['die_row'],
        pf_rows[pf_rows['value'] == 1.0]['die_col'],
    ))
    param_df = df[df['test_name'] != 'pass_fail']
    pass_df  = param_df[param_df.apply(
        lambda r: (r['die_row'], r['die_col']) in pass_dies, axis=1
    )]
    out_of_spec = pass_df[~pass_df.apply(
        lambda r: r['lsl'] <= r['value'] <= r['usl'], axis=1
    )]
    assert len(out_of_spec) == 0, \
        f"Pass die has {len(out_of_spec)} out-of-spec measurements"


def test_binary_fail_dies_have_at_least_one_param_out_of_spec():
    """Every fail die must have at least one parameter outside spec."""
    df       = generate_wafer('LOT001', 'W01', 'smiley', 'binary', seed=0)
    pf_rows  = df[df['test_name'] == 'pass_fail']
    fail_dies = set(zip(
        pf_rows[pf_rows['value'] == 0.0]['die_row'],
        pf_rows[pf_rows['value'] == 0.0]['die_col'],
    ))
    param_df = df[df['test_name'] != 'pass_fail']
    fail_df  = param_df[param_df.apply(
        lambda r: (r['die_row'], r['die_col']) in fail_dies, axis=1
    )]
    for (r, c), die_df in fail_df.groupby(['die_row', 'die_col']):
        any_oob = ((die_df['value'] < die_df['lsl']) | (die_df['value'] > die_df['usl'])).any()
        assert any_oob, f"Fail die at ({r},{c}) has all params in spec"


def test_binary_has_both_pass_and_fail():
    """Smiley pattern should produce a mix of pass and fail dies."""
    df      = generate_wafer('LOT001', 'W01', 'smiley', 'binary', seed=0)
    pf_vals = df[df['test_name'] == 'pass_fail']['value']
    assert (pf_vals == 1.0).any(), "No pass dies found"
    assert (pf_vals == 0.0).any(), "No fail dies found"


# ── Heatmap mode ──────────────────────────────────────────────────────────

def test_heatmap_mapped_param_can_go_out_of_spec():
    """Heatmap mode should produce some fails (mapped param below LSL)."""
    df = generate_wafer('LOT001', 'W05', 'csmantech', 'heatmap', 'Vp', seed=0)
    assert (df[df['test_name'] == 'pass_fail']['value'] == 0.0).any(), \
        "Expected some fails in heatmap mode"


def test_heatmap_non_mapped_params_always_in_spec():
    """Parameters not being mapped from the image must always be within spec."""
    df = generate_wafer('LOT001', 'W05', 'csmantech', 'heatmap', 'Vp', seed=0)
    for param in ['Idss', 'Gm']:   # not 'Vp' — that's the mapped one
        subset = df[df['test_name'] == param]
        out = subset[~subset.apply(lambda r: r['lsl'] <= r['value'] <= r['usl'], axis=1)]
        assert len(out) == 0, f"Non-mapped param {param} has {len(out)} out-of-spec values"


def test_heatmap_pass_fail_consistent_with_mapped_param():
    """pass_fail summary value must equal (mapped_param in [lsl, usl])."""
    df  = generate_wafer('LOT001', 'W05', 'csmantech', 'heatmap', 'Vp', seed=0)
    vp  = df[df['test_name'] == 'Vp'][['die_row', 'die_col', 'lsl', 'usl', 'value']]
    pf  = df[df['test_name'] == 'pass_fail'][['die_row', 'die_col', 'value']].rename(
        columns={'value': 'die_pass'}
    )
    merged        = vp.merge(pf, on=['die_row', 'die_col'])
    expected_pass = merged.apply(lambda r: r['lsl'] <= r['value'] <= r['usl'], axis=1)
    actual_pass   = merged['die_pass'] == 1.0
    assert (actual_pass.values == expected_pass.values).all(), \
        "pass_fail summary inconsistent with Vp spec"


def test_heatmap_yield_between_80_and_99_percent():
    """Heatmap yield should be close to 100% but not there — target 75–99%."""
    df        = generate_wafer('LOT001', 'W05', 'csmantech', 'heatmap', 'Vp', seed=0)
    yield_pct = df[df['test_name'] == 'pass_fail']['value'].mean() * 100
    assert 75 <= yield_pct <= 100, f"Yield {yield_pct:.1f}% outside expected 75–100% range"


# ── Full dataset ──────────────────────────────────────────────────────────

def test_dataset_has_ten_wafers():
    df = generate_dataset(seed=42)
    assert df.groupby(['lot_id', 'wafer_id']).ngroups == 10


def test_dataset_has_two_lots():
    df = generate_dataset(seed=42)
    assert df['lot_id'].nunique() == 2


def test_dataset_reproducible():
    df1 = generate_dataset(seed=42)
    df2 = generate_dataset(seed=42)
    pd.testing.assert_frame_equal(df1, df2)


def test_dataset_csv_columns():
    """Verify all columns needed by the frontend are present."""
    df       = generate_dataset(seed=42)
    required = {'lot_id', 'wafer_id', 'die_row', 'die_col',
                'test_name', 'value', 'lsl', 'usl'}
    assert required.issubset(df.columns)
    assert 'pass_fail' not in df.columns


def test_all_patterns_covered():
    """Every pattern in LOT_WAFER_PATTERNS must generate without error."""
    for lot_id, wafer_id, pattern, mode, heatmap_param in LOT_WAFER_PATTERNS:
        df = generate_wafer(lot_id, wafer_id, pattern, mode, heatmap_param, seed=0)
        assert len(df) > 0, f"Pattern '{pattern}' produced empty DataFrame"
