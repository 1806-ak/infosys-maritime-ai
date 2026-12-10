"""Install new help answers once. Existing Admin-edited answers always win."""
import json
from pathlib import Path
from member2_extension import normalize

def seed():
    import copilot_pro as cp
    rows=json.loads(Path(__file__).with_name('plus_questions.json').read_text())
    have={normalize(r['question']) for r in cp.taught_rows()};added=0
    for r in rows:
        if normalize(r['question']) in have:continue
        if cp.teach(r['question'],r['answer'],r['keywords'],'Member 2 Copilot Plus help'):
            have.add(normalize(r['question']));added+=1
    return {'added':added,'taught_total':len(cp.taught_rows())}
if __name__=='__main__':print(seed())
