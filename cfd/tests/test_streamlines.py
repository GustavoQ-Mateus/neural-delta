from pathlib import Path

from nd_cfd.streamlines import streamlines_csv

VTP = """<?xml version='1.0'?>
<VTKFile type='PolyData'><PolyData><Piece NumberOfPoints='3' NumberOfLines='2'>
<Points><DataArray Name='Points' format='ascii'>0 0 0 1 0 0 0 1 0</DataArray></Points>
<Lines>
<DataArray Name='connectivity' format='ascii'>0 1 2</DataArray>
<DataArray Name='offsets' format='ascii'>2 3</DataArray>
</Lines>
<PointData><DataArray Name='U' format='ascii'>70 0 0 60 1 0 50 0 1</DataArray></PointData>
</Piece></PolyData></VTKFile>
"""


def test_each_line_of_the_vtp_becomes_its_own_track(tmp_path: Path) -> None:
    source = tmp_path / "track0.vtp"
    source.write_text(VTP, encoding="utf-8")

    content = streamlines_csv(source)

    assert content.splitlines() == ["track,x,y,z,U_x,U_y,U_z", "0,0,0,0,70,0,0", "0,1,0,0,60,1,0", "1,0,1,0,50,0,1"]
