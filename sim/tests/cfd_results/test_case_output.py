import json
from pathlib import Path

import numpy as np
import pytest
from cfd_cases import write_case

from neural_delta.aero.mode import AeroMode
from neural_delta.cfd_results.case_output import read_case_output
from neural_delta.cfd_results.text_table import MalformedOutputError, read_text_table


def test_the_table_takes_its_column_names_from_the_last_header_line_that_starts_with_time(tmp_path: Path) -> None:
    path = tmp_path / "table.dat"
    path.write_text("# first\n# Time \tCd \tCl\n#\n# Time    \tA    \tB\n1\t2.5\t3.5\n2\t4.5\t5.5\n", encoding="utf-8")

    table = read_text_table(path)

    assert table.columns == ("Time", "A", "B")
    assert table.numbers("B").tolist() == [3.5, 5.5]


def test_a_row_with_a_missing_value_is_refused_and_named(tmp_path: Path) -> None:
    path = tmp_path / "table.dat"
    path.write_text("# Time\tA\tB\n1\t2.5\t3.5\n2\t4.5\n", encoding="utf-8")

    with pytest.raises(MalformedOutputError, match="table.dat"):
        read_text_table(path)


def test_a_table_without_a_column_header_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "table.dat"
    path.write_text("# only comments\n1\t2\n", encoding="utf-8")

    with pytest.raises(MalformedOutputError, match="column"):
        read_text_table(path)


def test_a_missing_column_is_refused_and_named(tmp_path: Path) -> None:
    path = tmp_path / "table.dat"
    path.write_text("# Time\tA\n1\t2.5\n", encoding="utf-8")
    table = read_text_table(path)

    with pytest.raises(MalformedOutputError, match="no column Cd"):
        table.numbers("Cd")


def test_the_case_output_has_the_drag_and_lift_series_of_every_iteration(tmp_path: Path) -> None:
    case = write_case(tmp_path / "case", drag=np.linspace(0.9, 0.8, 5), lift=-2.2, iterations=5)

    output = read_case_output(case)

    assert output.drag.tolist() == pytest.approx(np.linspace(0.9, 0.8, 5).tolist())
    assert output.lift.tolist() == pytest.approx([-2.2] * 5)
    assert output.iteration_count == 5


def test_only_the_initial_residual_columns_are_read_and_the_text_and_flag_columns_are_left_out(tmp_path: Path) -> None:
    case = write_case(tmp_path / "case", drag=0.9, lift=-2.2, iterations=3, residuals={"p_initial": [1e-3, 1e-4, 1e-5]})

    output = read_case_output(case)

    assert sorted(output.residuals) == [
        "Ux_initial",
        "Uy_initial",
        "Uz_initial",
        "k_initial",
        "omega_initial",
        "p_initial",
    ]
    assert output.residuals["p_initial"].tolist() == pytest.approx([1e-3, 1e-4, 1e-5])


def test_the_case_meta_gives_the_mode_the_mesh_and_the_run_context(tmp_path: Path) -> None:
    case = write_case(
        tmp_path / "case", drag=0.9, lift=-2.2, iterations=2, mode=AeroMode.STRAIGHT_MODE, mesh="fine", cell_count=42
    )

    meta = read_case_output(case).meta

    assert meta.mode is AeroMode.STRAIGHT_MODE
    assert (meta.mesh, meta.mesh_cell_count, meta.geometry_version) == ("fine", 42, "1.0.2")
    assert meta.openfoam_version == "v2606"
    assert meta.mesh_settings["surface_levels"] == [4, 5]


def test_a_case_commit_that_is_null_is_accepted(tmp_path: Path) -> None:
    case = write_case(tmp_path / "case", drag=0.9, lift=-2.2, iterations=2, case_commit=None)

    assert read_case_output(case).meta.case_git_commit is None


def test_drag_and_residuals_with_different_iteration_counts_are_refused(tmp_path: Path) -> None:
    case = write_case(tmp_path / "case", drag=0.9, lift=-2.2, iterations=4)
    solver_info = case / "postProcessing" / "residuals" / "solverInfo.dat"
    lines = solver_info.read_text(encoding="utf-8").splitlines()
    solver_info.write_text("\n".join(lines[:-1]) + "\n", encoding="utf-8")

    with pytest.raises(MalformedOutputError, match="iterations"):
        read_case_output(case)


def test_a_missing_file_is_reported_with_its_name(tmp_path: Path) -> None:
    case = write_case(tmp_path / "case", drag=0.9, lift=-2.2, iterations=2)
    (case / "case-meta.json").unlink()

    with pytest.raises(MalformedOutputError, match="case-meta.json"):
        read_case_output(case)


def test_a_case_meta_without_the_mesh_cell_count_is_refused(tmp_path: Path) -> None:
    case = write_case(tmp_path / "case", drag=0.9, lift=-2.2, iterations=2)
    meta_path = case / "case-meta.json"
    document = json.loads(meta_path.read_text(encoding="utf-8"))
    del document["mesh_cell_count"]
    meta_path.write_text(json.dumps(document), encoding="utf-8")

    with pytest.raises(MalformedOutputError, match="mesh_cell_count"):
        read_case_output(case)
