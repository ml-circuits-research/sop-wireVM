"""Select after all development requests. An unavailable operation is a miss."""
def on_full_panel(rows):
    winners={}
    scores={}
    for mode in ('toolVSS','wireVSS'):
        by_arm={row['arm']:row for row in rows if row['model']==mode}
        assert set(by_arm)=={'baseline','plain','typed'}
        assert all(r['total']==(19703 if a=='baseline' else 20604) for a,r in by_arm.items())
        scores[mode]={a:max(r['counts']) for a,r in by_arm.items()}
        winners[mode]=max(scores[mode],key=scores[mode].get)
    return dict(main=winners,language=max(('plain','typed'),key=scores['wireVSS'].get),
                successes=scores,total=20604)
