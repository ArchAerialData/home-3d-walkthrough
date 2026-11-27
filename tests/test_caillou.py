import pytest
from walkthrough.caillou import (bounds, enlarge_html, triangle_box_overlap, chair_back_translation_html,
    furniture_translation_plan_html, REMOVED_FURNITURE_SOURCE_IDS)


def test_approved_tv_placement():
    b = bounds(map(enlarge_html, [(14.27, 3, 13.515), (14.39, 6.47, 19.685)]))
    assert b['min'] == pytest.approx([14.255, 3, 11.3555])
    assert b['max'] == pytest.approx([14.375, 8.899, 21.8445])
    assert 8.946932509376959 - b['max'][1] > 0.0479


def test_chair_local_back_translation_preserves_vertical_and_distance():
    x,y,z=chair_back_translation_html()
    assert y==0
    assert (x*x+z*z)**.5==pytest.approx(3)
    assert (x,z)==pytest.approx((-1.932653061713073,-2.2945265618534654))


def test_furniture_revision_scope_and_table_bottle_support():
    plan = furniture_translation_plan_html()
    assert len(plan) == 6
    ids = [sid for row in plan for sid in row['meshSourceIds']]
    assert len(ids) == len(set(ids)) == 15
    assert set(ids).isdisjoint(REMOVED_FURNITURE_SOURCE_IDS)
    assert all(row['translation_html_ft'][1] == 0 for row in plan)
    assert plan[0]['translation_html_ft'] == pytest.approx([-3.932653061713073, 0, -2.2945265618534654])
    assert [11.3 + plan[1]['translation_html_ft'][0], 1.58, 9.4 + plan[1]['translation_html_ft'][2]] == pytest.approx([8.5, 1.58, 7.8])
    assert plan[1]['translation_html_ft'] == plan[2]['translation_html_ft']
    assert len({tuple(p['translation_html_ft']) for p in plan[3:]}) == 1


@pytest.mark.parametrize('triangle,expected', [
    ([(.2,.2,.2),(.8,.2,.2),(.2,.8,.2)],True),
    ([(.2,.2,1),(.8,.2,1),(.2,.8,1)],True),
    ([(.2,.2,1.01),(.8,.2,1.01),(.2,.8,1.01)],False),
    ([(.9,1.2,.5),(1.2,.9,.5),(1.2,1.2,.5)],False),
    ([(-2,.5,.5),(2,.5,.5),(.5,2,.5)],True),
])
def test_triangle_box_separating_axes(triangle,expected):
    assert triangle_box_overlap(triangle,{'min':[0,0,0],'max':[1,1,1]}) is expected
