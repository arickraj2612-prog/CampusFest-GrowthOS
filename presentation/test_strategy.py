"""Regression checks for the published recommendation. Run from the repository root."""
from pathlib import Path
import re
import sys
from zipfile import ZipFile
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.strategy import presets,simulate
import pytest


@pytest.mark.parametrize("name,expected", [("Conservative",1885),("Base",2724),("Stretch",3200)])
def test_scenario(name,expected):
    assert simulate(**presets()[name])["attendees"]==expected


def test_stretch_overflow():
    assert simulate(**presets()["Stretch"])["overflow"]==117


def test_incrementality_and_score():
    s=simulate(**presets()["Base"])
    assert s["attributed_floor"]==1420
    assert s["incremental"]==1304
    assert s["details"]==pytest.approx(dict(clubs=408,crew=272,activation=148,ambassadors=340,paid=136))
    assert s["allocated"]==270000 and s["remaining"]==30000


def test_budget_reallocation():
    f=presets()["Base"]
    f["budget"]=240000
    with pytest.raises(ValueError): simulate(**f)
    f["allocations"]["paid"]=5000
    assert simulate(**f)["attendees"]==2601


@pytest.mark.parametrize("field,value",[("attendance_rate",1.01),("overlap",float("nan")),("capacity",0),("capacity",7.5),("registration_rate",-.1)])
def test_invalid_inputs(field,value):
    f=presets()["Base"];f[field]=value
    with pytest.raises(ValueError):simulate(**f)


def test_show_up_saturation():
    f=presets()["Base"];f["attendance_rate"]=.98
    with pytest.raises(ValueError):simulate(**f)


def test_overlap_sensitivity():
    f=presets()["Base"];f["overlap"]=.3
    assert simulate(**f)["attendees"]==2571


def test_zero_inputs():
    f=presets()["Base"];f.update(owned_reach=0,walk_ins=0,allocations={k:0 for k in f["allocations"]})
    s=simulate(**f);assert s["attendees"]==0 and s["cost_per_attendee"] is None


def test_pdf_pages_and_identity():
    pdf=(ROOT/"submission"/"RISA_Growth_Strategy_Arick_Das.pdf").read_bytes()
    assert len(re.findall(rb"/Type /Page\b",pdf))==3
    assert pdf.count(b"/MediaBox [0 0 1280 720]")==3
    assert b"Arick Das" in pdf.split(b"endstream")[0]
    assert b"2,724" in pdf and b"3,200" in pdf


def test_editable_slide_order_and_text():
    f=ROOT/"presentation"/"editable_source"/"CampusFest_Growth_Strategy.pptx"
    with ZipFile(f) as z:
        paths=sorted(p for p in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml",p))
        assert len(paths)==3
        text=[list(ET.fromstring(z.read(p)).itertext()) for p in paths]
        assert any("Arick Das" in t for t in text[0])
        assert any("co-hosts" in t for t in text[1])
        assert any("holdouts" in t for t in text[2])
