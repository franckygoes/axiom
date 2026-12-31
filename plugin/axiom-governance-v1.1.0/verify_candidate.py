#!/usr/bin/env python3
"""CP-003 read-only checks: candidate package and real Prompt Kernel contract."""
import argparse, copy, hashlib, json, pathlib, re, sys, unittest
HERE=pathlib.Path(__file__).resolve().parent
P=HERE/'axiom-governance'
parser=argparse.ArgumentParser();parser.add_argument('--repo',type=pathlib.Path,required=True)
repo=parser.parse_args().repo.resolve()
k=repo/'AXIOM_PLATFORM/components/prompt_kernel'
sys.path.insert(0,str(k))
from axiom_prompt_kernel.compiler import compile_prompt_contract
names={'axiom-prompty','axiom-elite','axiom-validation','axiom-scoring','axiom-decision'}
base=json.loads((k/'examples/minimal_pass.json').read_text())
policy=json.loads((k/'policies/axiom_elite_v1_4_policy.json').read_text())
class CandidateTests(unittest.TestCase):
 def test_manifest(self):
  m=json.loads((P/'plugin.json').read_text()); old=json.loads((repo/'plugin/axiom-governance/plugin.json').read_text());
  self.assertEqual(m['name'],old['name']); self.assertEqual(m['version'],'1.1.0');self.assertEqual(m['$schema'],old['$schema']);self.assertEqual(m['extensions']['com.openai']['interface']['defaultPrompt'],old['extensions']['com.openai']['interface']['defaultPrompt']);self.assertNotIn('email',m['author'])
 def test_five_skills(self):
  self.assertEqual({q.name for q in (P/'skills').iterdir()},names)
  for n in names:
   text=(P/'skills'/n/'SKILL.md').read_text();self.assertRegex(text,rf'^---\nname: {n}\ndescription: [^\n]+\n---\n'); self.assertTrue((P/'skills'/n/'agents/openai.yaml').is_file());self.assertTrue((P/'skills'/n/'references/contracts-and-evals.md').is_file())
 def test_unrelated_skills_intact(self):
  for n in names-{'axiom-prompty','axiom-elite'}:
   for f in ('SKILL.md','agents/openai.yaml','references/contracts-and-evals.md'):
    self.assertEqual((P/'skills'/n/f).read_bytes(),(repo/'.agents/skills'/n/f).read_bytes())
 def test_documented_proposal_not_authority(self):
  t=(P/'skills/axiom-elite/SKILL.md').read_text();self.assertIn('[PROPOSED EXECUTION CONTRACT]',t);self.assertIn('ne jamais prétendre avoir exécuté le compilateur',t);self.assertIn('A3` ne doit pas être appliqué',t);self.assertIn('Ne jamais produire la validation indépendante',t);self.assertEqual(policy['adaptation']['maximum_unbenchmarked_level'],'A2');self.assertFalse(policy['adaptation']['a4_allowed'])
 def test_deterministic_handoff(self):
  r=compile_prompt_contract(base);self.assertEqual(r,compile_prompt_contract(base));self.assertIn('execution_spec',r);self.assertNotIn('candidate_output',r)
 def build(self,level,required=False,gate=False,rating=None):
  x=copy.deepcopy(base);x['execution_context'].update(requested_adaptation_level=level,adaptation_required=required,human_gate_available=gate)
  if rating is not None:
   for f in x['risk_inputs'].values():f.update(rating=rating,rationale='Synthetic CP003 test only.')
  return compile_prompt_contract(x)
 def test_a3_optional(self):
  r=self.build('A3');self.assertEqual(r['status'],'PASS');self.assertEqual(r['decision_policy']['adaptation']['applied_level'],'A2');self.assertTrue(r['decision_policy']['adaptation']['capped'])
 def test_a3_required_no_gate(self): self.assertEqual(self.build('A3',True)['status'],'BLOCK')
 def test_a3_required_human_gate(self): self.assertEqual(self.build('A3',True,True)['status'],'ESCALATE')
 def test_a4_not_applied(self): self.assertEqual(self.build('A4')['decision_policy']['adaptation']['applied_level'],'A2')
 def test_moderate_and_high(self):
  for n,band in ((2,'MODERATE'),(3,'HIGH')):
   r=self.build('A3',rating=n);self.assertEqual(r['risk_assessment']['risk_band'],band);self.assertEqual(r['decision_policy']['decision_mode'],'STRICT');self.assertEqual(r['decision_policy']['adaptation']['applied_level'],'A1')
 def test_critical(self):
  r=self.build('A3',rating=4);self.assertEqual(r['risk_assessment']['risk_band'],'CRITICAL');self.assertEqual(r['decision_policy']['adaptation']['applied_level'],'A0');self.assertEqual(r['status'],'BLOCK')
if __name__=='__main__': unittest.main(argv=[sys.argv[0]],verbosity=2)
