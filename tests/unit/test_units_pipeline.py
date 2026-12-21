import csv, gzip, json, random, tempfile, unittest, itertools
from pathlib import Path
from rnatr_scout import rnatr_units as u

class Tests(unittest.TestCase):
    def test_oracle(self):
        random_source=random.Random(61221)
        for unit in ['CAG','GCG','ATA','AGGT','AC','A','GCCGC','CCTG','CAGGAG','TGGAA']:
            for _ in range(125):
                s=''.join(random_source.choice('ACGT') for i in range(18))+unit*random_source.randint(0,12)+''.join(random_source.choice('ACGT') for i in range(18))
                lengths=[]
                for pos in range(len(s)):
                    n=0
                    while s.startswith(unit,pos+n*len(unit)):
                        n+=1
                    if n:
                        lengths.append((n,pos))
                best=max([v[0] for v in lengths] or [0])
                n,a,b,t=u.longest(s,unit,0,len(s),0,len(s))
                self.assertEqual(n,best)
                self.assertEqual(t,sum(k==n for k,j in lengths))
                if t==1:
                    self.assertEqual(s[a:b],unit*n)

    def test_same_handling_for_all_target_ids(self):
        # Same tract and profile on both strands under a former special ID and a neutral ID.
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            seq = "CCCTCAAGTCCTTC" + "CAG" * 14 + "CAACAGCCGCCACC"
            reads = path / "reads.fq"
            reads.write_text("".join("@"+n+"\n"+s+"\n+\n"+"I"*len(s)+"\n"
                                     for n,s in [("plus",seq),("minus",u.rc(seq))]))
            calls = path / "calls.tsv"
            targets = ["HD_HTT", "unrelated", "not_profiled"]
            with calls.open("w") as f:
                writer = csv.DictWriter(f, u.REQUIRED, delimiter="\t")
                writer.writeheader()
                for rid,strand,raw in [("plus","+","AGC"),("minus","-","GCT")]:
                    for key in targets:
                        row = dict.fromkeys(u.REQUIRED, "test")
                        row.update(schema_version="0.4.2", caller_version="rnatr_general_repeat_caller_ref_v0.4.1",
                                   target_region_id=key, canonical_motif="AGC", oriented_motif=raw, strand=strand,
                                   read_id=rid, caller_record_id=rid+key, materialization_status="RETAINED_PRIMARY_EVENT",
                                   call_status="PASS", integration_status="CALLED", compound_status=u.SINGLE,
                                   sizing_status="EXACT_SPAN")
                        row.update(dict(zip(u.BOUNDS,[14,56,0,len(seq),14,56])))
                        writer.writerow(row)
            profile = path / "profile.tsv"
            profile.write_text("target_region_id\tunit\nHD_HTT\tCAG\nunrelated\tCAG\n")
            for mode,profiles,include_all,count in [
                ("default", None, False, 6), ("limited", profile, False, 4), ("mixed", profile, True, 6)
            ]:
                with self.subTest(mode=mode):
                    out = path / mode
                    u.run(calls,reads,out,profiles,include_all,unbound=True)
                    manifest = json.loads((out / "manifest.json").read_text())
                    self.assertEqual(manifest["include_all"], mode != "limited")
                    self.assertEqual(manifest["profiles"], {} if profiles is None else {k:"CAG" for k in targets[:2]})
                    with gzip.open(out / "complete_units.tsv.gz", "rt") as f:
                        rows = list(csv.DictReader(f, delimiter="\t"))
                    self.assertEqual(len(rows), count)
                    for row in rows:
                        explicit = profiles is not None and row["target_region_id"] in targets[:2]
                        self.assertEqual(row["unit_basis"], "USER_UNIT" if explicit else "CALLER_ROTATION")
                        self.assertEqual(row["flank_status"], "NOT_REQUESTED")
                        self.assertTrue(all(v == "." for k,v in row.items()
                                            if k.startswith("flank_") and k != "flank_status"))
                        if explicit:
                            self.assertEqual(row["raw_unit"], "CAG" if row["strand"] == "+" else "CTG")
                            self.assertEqual(row["screen_units"], "14")
                        else:
                            self.assertEqual(row["raw_unit"], row["oriented_motif"])
                            self.assertEqual(row["screen_units"], "13")

    def test_binding_and_atomic_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)
            reads=path/'read.fq'
            seq='CCCTCAAGTCCTTC'+'CAG'*14+'CAACAGCCGCCACC'
            reads.write_text('@seq1\n'+seq+'\n+\n'+'I'*len(seq)+'\n')
            row=dict.fromkeys(u.REQUIRED,'test')
            row.update(schema_version='0.4.2',caller_version='rnatr_general_repeat_caller_ref_v0.4.1',
                       target_region_id='HD_HTT',canonical_motif='AGC',oriented_motif='CAG',strand='+',
                       read_id='seq1',materialization_status='RETAINED_PRIMARY_EVENT',call_status='PASS',
                       integration_status='CALLED',compound_status='SINGLE_MOTIF',sizing_status='EXACT_SPAN')
            row.update(dict(zip(u.BOUNDS,[14,56,0,len(seq),14,58])))
            table=path/'general_repeat_calls.tsv'
            with table.open('w') as f:
                w=csv.DictWriter(f,list(row),delimiter='\t')
                w.writeheader()
                w.writerow(row)
            dest=path/'output'
            with self.assertRaises(ValueError):
                u.run(table,reads,dest)
            self.assertFalse(dest.exists())
            manifest=dict(manifest_version='test',validation={'status':'PASS'},scientific_contract={'evidence_schema':'0.4.2'},
                          run={'run_id':'test','sample_id':'test'},resources={'source_reads':{'sha256':u.sha(reads)}},
                          artifacts=[dict(logical_name=table.name,sha256=u.sha(table))])
            (path/'core_result_manifest.json').write_text(json.dumps(manifest))
            u.run(table,reads,dest)
            with gzip.open(dest/'complete_units.tsv.gz','rt') as f:
                r=next(csv.DictReader(f,delimiter='\t'))
                self.assertEqual(r['flank_status'],'NOT_REQUESTED')
                self.assertEqual(r['flank_longest_units'],'.')
                self.assertEqual(r['unit_basis'],'CALLER_ROTATION')
                self.assertEqual(r['screen_units'],'14')
            with self.assertRaises(FileExistsError):
                u.run(table,reads,dest)
            reads.write_text(reads.read_text().replace('CAG','CAT'))
            with self.assertRaises(ValueError):
                u.run(table,reads,path/'wrong_hash',unbound=True)
            self.assertFalse((path/'wrong_hash').exists())
            (path/'core_result_manifest.json').unlink()
            reads.write_text(reads.read_text().replace('seq1','seq2'))
            with self.assertRaises(ValueError):
                u.run(table,reads,path/'wrong_ids',unbound=True)
            self.assertFalse((path/'wrong_ids').exists())
