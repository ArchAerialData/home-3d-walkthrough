"""Renderer-free plan view of authored furniture footprints."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
ROOT=Path(__file__).resolve().parents[2]
fig,axes=plt.subplots(1,3,figsize=(12,6),dpi=110)
for i,ax in enumerate(axes,1):
    r=json.loads((ROOT/f'build/bailey/bailey_v{i}.json').read_text())
    ax.set_title(r['caption'].split(' · ')[0]);ax.set_xlim(0,10);ax.set_ylim(0,7);ax.set_aspect('equal')
    ax.add_patch(Rectangle((.204,.204),9.58,4.18,fill=False,edgecolor='black'))
    ax.add_patch(Rectangle((.204,4.39),3.69,2.6,fill=False,edgecolor='black'))
    ax.plot([6.4,6.4],[.204,4.39],color='gray',ls='--')
    for c in r['additionalColliders']:
        n0,n1,e0,e1=[x*.3048 for x in c['bounds']]
        ax.add_patch(Rectangle((e0,n0),e1-e0,n1-n0,facecolor=['#7c855d','#9ab4c3','#c7ba94'][i-1],alpha=.65,edgecolor='black'))
        ax.text((e0+e1)/2,(n0+n1)/2,c['id'].split('.')[1].replace('_','\n'),fontsize=5,ha='center',va='center')
    ax.plot([4.119,5.999],[4.365,4.365],color='red',linewidth=3)
    ax.set_xlabel('East (m)');ax.set_ylabel('North (m)');ax.grid(alpha=.15)
fig.suptitle('Bailey layouts — actual authored furniture footprints; red = original TV')
fig.tight_layout();fig.savefig(ROOT/'build/bailey/layout-review.png');plt.close(fig)
