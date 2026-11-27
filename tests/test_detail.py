"""Physical-scale and complete source-inventory contracts for natural detail."""
import pytest
from walkthrough.detail import vegetation_uv_scale,build_detail_plan

def test_small_and_large_vegetation_get_different_scale_without_changing_bounds():
    small={'min':[0,0,0],'max':[.5,1,.5]};large={'min':[0,0,0],'max':[18,18,18]}
    s=vegetation_uv_scale('foliage',small,.8);l=vegetation_uv_scale('foliage',large,.8)
    assert s[0]>=1 and l[0]>s[0]*10 and l[1]>s[1]*10
    assert small=={'min':[0,0,0],'max':[.5,1,.5]}

def test_cylinder_vertical_scale_uses_straight_height():
    assert vegetation_uv_scale('bark',{'min':[0,0,0],'max':[1,10,1]},.8)[1]==pytest.approx(3.81)

@pytest.mark.parametrize('size',[0,-1,float('nan'),float('inf')])
def test_reject_invalid_tile(size):
    with pytest.raises(ValueError):vegetation_uv_scale('foliage',{'min':[0,0,0],'max':[1,1,1]},size)

def test_requires_all_natural_materials():
    with pytest.raises(ValueError,match='Missing original'):
        build_detail_plan({'source_sha256':'hash'},{'materials':[]},{})
