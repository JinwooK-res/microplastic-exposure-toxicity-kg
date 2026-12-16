"""Unit tests; no external dependencies or raw data required."""
import csv, json, math, tempfile, unittest
from pathlib import Path
from coverage_engine import *

def p(**overrides):
    base=dict(profile_id="P1",polymer="PE",shape="sphere",size_low_um=70.,size_high_um=90.,target_route="food",weight_particles_week=30.,weight_ug_week=12.)
    return dict(base,**overrides)
def t(**overrides):
    base=dict(doi="10.1/test",experiment_type="Particle Only",polymer_code="PE",shape_code="sphere",particle_length_um=80.,model_raw="In Vivo",route_raw="Food",
              quality_particle_raw="Pass",quality_design_raw="Pass",quality_risk_raw="Pass")
    return dict(base,**overrides)

class CoverageTests(unittest.TestCase):
    def test_nested_levels(self):
        e=t(shape_code="fragment")
        self.assertEqual([pair_state(p(),e,Rules(level=i)) for i in range(1,5)],[YES,YES,NO,NO])
    def test_known_contradiction_beats_unknown(self):
        self.assertEqual(pair_state(p(),t(polymer_code="PP",shape_code=None),Rules()),NO)
    def test_unknown_not_no(self):
        self.assertEqual(assess(p(),[t(shape_code=None)],Rules())["status"],INDET)
        self.assertEqual(assess(p(),[t(shape_code="fragment")],Rules())["status"],UNMATCHED)
    def test_missing_profile(self):
        self.assertEqual(assess(p(shape=None),[t(polymer_code="PP")],Rules())["status"],INDET)
    def test_size_contains_intersects_disjoint_and_boundary(self):
        self.assertEqual(size_check(p(size_low_um=40,size_high_um=160),t(),2),YES)
        self.assertEqual(size_check(p(size_low_um=30,size_high_um=60),t(),2),UNKNOWN)
        self.assertEqual(size_check(p(size_low_um=161,size_high_um=170),t(),2),NO)
        self.assertEqual(size_check(p(size_low_um=80,size_high_um=80),t(),1),YES)
    def test_route_policy(self):
        self.assertEqual(pair_state(p(),t(route_raw="Gavage"),Rules(route_policy="direct")),NO)
        self.assertEqual(pair_state(p(),t(route_raw="Gavage"),Rules(route_policy="proxy")),YES)
        self.assertEqual(pair_state(p(),t(model_raw="In Vitro",route_raw="In Vitro"),Rules()),NO)
        self.assertEqual(pair_state(p(),t(route_raw=None),Rules()),UNKNOWN)
    def test_quality(self):
        self.assertEqual(pair_state(p(),t(quality_risk_raw="Fail"),Rules()),NO)
        self.assertEqual(pair_state(p(),t(quality_risk_raw="Scoring Not Available"),Rules()),UNKNOWN)
        self.assertEqual(pair_state(p(),t(quality_risk_raw="Fail"),Rules(quality="any")),YES)
        self.assertEqual(pair_state(p(),t(experiment_type="Chemical Co-Exposure"),Rules(quality="any")),NO)
    def test_study_counts_not_rows(self):
        a=assess(p(),[t(),t(),t()],Rules(min_dois=2))
        self.assertEqual((a["candidate_rows"],a["candidate_dois"],a["status"]),(3,1,UNMATCHED))
        self.assertEqual(assess(p(),[t(),t(doi="10.1/second",shape_code=None)],Rules(min_dois=2))["status"],INDET)
        self.assertEqual(assess(p(),[t(),t(doi="10.1/second")],Rules(min_dois=2))["status"],MATCHED)
    def test_weighted_partitions(self):
        profiles=[p(profile_id="1",weight_particles_week=55,weight_ug_week=1),p(profile_id="2",weight_particles_week=35,weight_ug_week=9),p(profile_id="3",weight_particles_week=10,weight_ug_week=0)]
        assessed=[{"profile_id":str(j+1),"status":s} for j,s in enumerate((MATCHED,UNMATCHED,INDET))]
        c=coverage(profiles,assessed,"number")
        self.assertAlmostEqual(c["conditional"],55/90);self.assertEqual(c["lower"],.55);self.assertEqual(c["upper"],.65);self.assertEqual(c["indeterminate_share"],.1)
        self.assertEqual(coverage(profiles,assessed,"mass")["conditional"],.1)
        self.assertEqual(coverage(profiles,assessed,"profiles")["conditional"],.5)
        self.assertFalse(coverage([p(weight_particles_week=None)],[{"profile_id":"P1","status":MATCHED}],"number")["available"])
        self.assertIsNone(coverage([p(weight_particles_week=0)],[{"profile_id":"P1","status":MATCHED}],"number")["conditional"])
        self.assertIsNone(coverage([p()],[{"profile_id":"P1","status":INDET}],"number")["conditional"])
        self.assertIsNone(coverage([],[],"number")["lower"])
    def test_input_validation(self):
        demo=Path(__file__).parent.parent/"data/synthetic_joint_profiles.csv"
        self.assertEqual(len(load_profiles(demo,"synthetic")),7)
        with self.assertRaises(ValueError):load_profiles(demo,"real",True)
        with self.assertRaises(ValueError):Rules(factor=.5)
        with self.assertRaises(ValueError):positive("nan","size")
        with self.assertRaises(ValueError):positive("-1","weight",True)
        with self.assertRaises(ValueError):canonical("unmapped-new-polymer",POLYMERS,"polymer")
    def test_matrix_monotonicity(self):
        d=json.loads((Path(__file__).parent.parent/"data/coverage_demo_matrix.json").read_text())
        self.assertEqual(len(d["scenarios"]),128)
        for factor in (1,1.5,2,3):
          for route in ("direct","proxy"):
           for quality in ("any","all_pass"):
            for min_dois in (1,2):
             sets=[]
             for level in (1,2,3,4):
              a=d["scenarios"][f"{level}|{factor:g}|{route}|{quality}|{min_dois}"]["assessment"]
              sets.append({i for i,x in enumerate(a) if x[0]==MATCHED})
             self.assertTrue(all(b<=a for a,b in zip(sets,sets[1:])))
        self.assertAlmostEqual(d["scenarios"][d["default"]]["reference"][0][0],55/90)
    def test_empty_toxicity_rejected(self):
        with self.assertRaises(ValueError):analyze([p()],[],Rules())

if __name__=="__main__":unittest.main(verbosity=2)
