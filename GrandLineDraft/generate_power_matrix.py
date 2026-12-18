#!/usr/bin/env python3
"""Regenerate the One Piece matchup matrix for Grand Line Draft 6.3.0.

Run from the project root: python generate_power_matrix.py
The script never alters Naruto data. It preserves prior counter/manual calibration
offsets while applying the current duel weights to every unordered pair.
"""
from __future__ import annotations
import csv, gzip, json, math
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parent
RATINGS=ROOT/'character_ratings.json'
MATCHUPS=ROOT/'matchup_results.json.gz'
N=15000; SCALE=5.8; SEED=20261218
WEIGHTS={"power":.49,"haki":.16,"abilities":.12,"versatility":.03,"offense":.05,"defense":.05,"speed":.04,"endurance":.04,"battle_iq":.02}

def duel_rating(p):
    stats=p.get('combat_stats',{}); w=WEIGHTS.copy()
    values={"power":float(p.get('power',50)),"abilities":float(p.get('abilities',50)),"versatility":float(p.get('versatility',50)),
      "offense":float(stats.get('offense',50)),"defense":float(stats.get('defense',50)),"speed":float(stats.get('speed',50)),
      "endurance":float(stats.get('endurance',50)),"battle_iq":float(stats.get('battle_iq',p.get('intelligence',50)))}
    if p.get('haki_status')=='bestätigt' and isinstance(p.get('haki_score'),(int,float)): values['haki']=float(p['haki_score'])
    else: w.pop('haki',None)
    base=sum(values[k]*v for k,v in w.items())/sum(w.values())
    intel=max(0.0,min(100.0,float(p.get('intelligence',50))))
    bonus=round(max(0.0,min(.45,(intel-50)/50*.45)),3)
    return min(100.0,max(0.0,base+bonus*.25))

def main():
    data=json.loads(RATINGS.read_text(encoding='utf-8')); chars=data['characters']
    with gzip.open(MATCHUPS,'rt',encoding='utf-8') as f: rows=json.load(f)
    scores={name:duel_rating(p) for name,p in chars.items()}
    rng=np.random.Generator(np.random.PCG64(SEED)); out=[]
    for row in rows:
        a,b=row['a'],row['b']; mod=float(row.get('matchup_modifier',0) or 0)
        if 'calibration_offset' in row: offset=float(row['calibration_offset'])
        else:
            oldp=max(.0005,min(.9995,float(row.get('expected_a_win_probability',row.get('a_win_probability',50)))/100))
            oldmargin=SCALE*math.log(oldp/(1-oldp))
            offset=oldmargin-(float(row.get('base_score_gap',0))+mod)
        gap=scores[a]-scores[b]; margin=gap+mod+offset
        p=1/(1+math.exp(max(-20,min(20,-margin/SCALE)))); p=max(.0005,min(.9995,p))
        wa=int(rng.binomial(N,p)); wb=N-wa; q=100*wa/N
        r=dict(row); r.update({"winner_lean":a if p>=.5 else b,"a_wins_simulated":wa,"b_wins_simulated":wb,"simulations_per_pair":N,
          "a_win_probability":round(q,3),"win_probability":round(q,3),"expected_a_win_probability":round(100*p,3),
          "base_score_gap":round(gap,6),"matchup_modifier":round(mod,6),"calibration_offset":round(offset,6),
          "simulation_method":"v6.3.0 binomial Monte Carlo; duel score weights Power 49%, confirmed Haki 16%, abilities 12%, versatility 3%, offense 5%, defense 5%, speed 4%, endurance 4%, Battle IQ 2%; logistic scale 5.8; seed 20261215.",
          "evidence_cutoff":"One Piece manga chapter 1201 · 07.12.2026",
          "provisional_spoiler_basis":"Brook only: pre-release chapter-1202 spoiler summary checked 18.12.2026; official release scheduled 20.12.2026","monte_carlo_standard_error_pp":round(100*math.sqrt(p*(1-p)/N),4)})
        out.append(r)
    assert len(out)==len(chars)*(len(chars)-1)//2
    assert len({tuple(sorted((r['a'],r['b']))) for r in out})==len(out)
    with gzip.open(MATCHUPS,'wt',encoding='utf-8',compresslevel=9) as f: json.dump(out,f,ensure_ascii=False,separators=(',',':'))
    with (ROOT/'POWER_MATRIX_V6_3_MATCHUPS.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';'); w.writerow(['Charakter A','Charakter B','A Gewinnchance %','B Gewinnchance %','A Siege / 15000','B Siege / 15000','Konfidenz','Begründung','Spezialfaktoren'])
        for r in out: w.writerow([r['a'],r['b'],r['a_win_probability'],round(100-r['a_win_probability'],3),r['a_wins_simulated'],r['b_wins_simulated'],r['confidence'],r['reason'],' | '.join(r.get('special_factors',[]))])
    ranking_path=ROOT/'POWER_MATRIX_V6_3_RANKINGS.csv'
    ranked=sorted(chars.items(), key=lambda item:(-float(item[1].get('power',0)), item[0]))
    with ranking_path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';'); w.writerow(['Rang','Charakter','Power Level','Haki Gesamt','Haki Status','Fähigkeiten','Vielseitigkeit','Kopfgeld','Konfidenz','Begründung'])
        for rank,(name,pf) in enumerate(ranked,1):
            w.writerow([rank,name,pf.get('power'),pf.get('haki_score') if pf.get('haki_score') is not None else '–',pf.get('haki_status','unbekannt'),pf.get('abilities'),pf.get('versatility'),pf.get('bounty'),pf.get('confidence'),pf.get('rationale','')])
    print(f'Regenerated {len(out):,} unique matchups × {N:,} draws = {len(out)*N:,} simulated outcomes.')

if __name__=='__main__': main()
