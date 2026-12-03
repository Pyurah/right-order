"""Live acceptance smoke test: exercises real retrieval and both assessment calls."""
import json,server
if not server.PROVIDER.ready: raise SystemExit("Configure the selected AI provider before running the live test.")
print(f"Testing {server.PROVIDER.label} / {server.PROVIDER.model}",flush=True)
case={'case':'A school plans to allow AI to compose pupils’ essays. Its stated educational goal is to develop writing and reasoning. Should it permit this?','mode':'independent'}
q=server.process('/api/questions',case)
d={**case,'token':q['token'],'answers':['The school states the goal is independent writing and reasoning; effects of the policy are not yet established.','Education and intellectual development are ends; time efficiency and technology can be means.','Teachers owe pupils genuine instruction; pupils have duties of honest authorship and effort.','AI could provide feedback or questions instead of writing the assessed essay for the pupil.','A different assignment assessing AI literacy could justify different rules.']}
f=server.process('/api/followup',d)
r=server.process('/api/assessment',{**d,'token':f['token'],'followup':'A critic may argue that AI can expand access for students with disabilities. Accommodations should be designed to support the actual educational objective.','proposal':'Permit AI feedback and suitable accommodations while preserving independent authorship where writing is the assessed skill.','why':'Tools should serve the educational end rather than replace the activity through which the pupil develops the skill.','confirmed':True})
print(json.dumps(r,indent=2,ensure_ascii=False))
