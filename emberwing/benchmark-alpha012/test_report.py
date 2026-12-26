#!/usr/bin/env python3
"""Deterministic tests; no browser, network, or user data."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from report import summarize, render, live_valid, offline_valid, atomic_write
from benchmark import fixture, measure, Failed

def valid(b=100, l=200, load=10, t=100):
    return {"status":"ok","verified":True,"turns":t,"baseline":[b]*10,"loaded":[l]*10,
            "load_s":load,"response_s":[2,4,3]}

def data():
    return {"synthetic":True,"environment":{"OS":"synthetic <template>"},"rounds":[
        {"round":1,"live":{"firefox":valid(l=200),"emberwing-default":valid(b=80,l=150,load=8),"emberwing-recent":valid(b=80,l=120)}},
        {"round":2,"live":{"firefox":valid(l=100),"emberwing-default":valid(l=120),"emberwing-recent":valid(t=101)}},
        {"round":3,"live":{"firefox":valid(),"emberwing-default":{"status":"failed","stage":"load","reason":"timeout"},"emberwing-recent":{"status":"pending"}},
         "offline":{"status":"ok","verified":True,"baseline":[50]*10,"loaded":[70]*10,"index_s":3,"page_s":1,"search_s":2,"draft_s":4}}
    ]}

class TestReport(unittest.TestCase):
    def test_paired_math(self):
        r=summarize(data())["comparisons"]["firefox vs emberwing-default"]
        self.assertEqual(r["n"],2)
        self.assertAlmostEqual(r["pairs"][0]["saved_percent"],25)
        self.assertAlmostEqual(r["pairs"][0]["incremental_saved_MiB"],30)
        self.assertAlmostEqual(r["pairs"][1]["saved_percent"],-20)
        self.assertAlmostEqual(r["medians"]["saved_percent"],2.5)
        self.assertEqual(r["medians"]["saved_MiB"],15)
        self.assertEqual(r["medians"]["load_saved_s"],1)
        self.assertEqual(r["excluded"][0]["round"],3)
    def test_turn_mismatch_and_failed(self):
        r=summarize(data())["comparisons"]["emberwing-default vs emberwing-recent"]
        self.assertEqual(r["n"],1)
        self.assertIn("counts differ",r["excluded"][0]["reason"])
        self.assertEqual(r["excluded"][1]["round"],3)
    def test_no_pair(self):
        d={"rounds":[{"round":1,"live":{"firefox":valid(),"emberwing-default":{"status":"failed"}}}]}
        r=summarize(d)["comparisons"]["firefox vs emberwing-default"]
        self.assertEqual(r["n"],0)
        self.assertEqual(r["medians"],{})
        self.assertNotIn("saved_percent",r["medians"])
    def test_invalid_measurements(self):
        for field,value in [("verified",False),("turns",20),("turns", True),("loaded",[0]*10),
                            ("loaded",[100]*9),("baseline",[float("nan")]*10),("load_s",float("inf")),
                            ("response_s",[1,2]),("response_s",[1,2,-1]),("status","failed")]:
            r=valid();r[field]=value
            self.assertFalse(live_valid(r),field)
    def test_offline_isolation(self):
        d=data(); o=summarize(d)["offline"]
        self.assertEqual(o["valid"],1);self.assertEqual(o["medians"]["incremental_MiB"],20)
        self.assertEqual(o["medians"]["draft_s"],4)
        d["rounds"][2]["offline"]["draft_s"]=None
        self.assertEqual(summarize(d)["offline"]["valid"],0)
        d2={"rounds":[{"round":1,"live":{},"offline":data()["rounds"][2]["offline"]}]}
        r=summarize(d2)
        self.assertEqual(r["live"]["firefox"]["scheduled"],0)
        self.assertEqual(r["comparisons"]["firefox vs emberwing-default"]["n"],0)
        self.assertEqual(r["comparisons"]["firefox vs emberwing-default"]["excluded"],[])
    def test_failure_counts(self):
        r=summarize(data())["live"]["emberwing-default"]
        self.assertEqual((r["scheduled"],r["attempted"],r["valid"]),(3,3,2))
        self.assertEqual(summarize(data())["live"]["emberwing-recent"]["attempted"],2)
    def test_html(self):
        x=render(data())
        self.assertIn("SYNTHETIC TEST DATA",x)
        self.assertIn("Node.js file experiment",x)
        self.assertIn("timeout",x)
        self.assertIn("&lt;template&gt;",x)
        self.assertNotIn("synthetic <template>",x)
        self.assertIn("Offline reader",x)
    def test_atomic_write(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"out.json"
            atomic_write(f,json.dumps(data()))
            self.assertTrue(json.loads(f.read_text())["synthetic"])
            self.assertEqual(f.stat().st_mode & 0o777,0o600)
            atomic_write(f,"new");self.assertEqual(f.read_text(),"new")
            self.assertFalse(f.with_name("out.json.tmp").exists())
    def test_fixture(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"fixture.txt"; f=fixture(p,100)
            rows=p.read_text().splitlines()
            self.assertEqual(len(rows),100)
            self.assertEqual(sum("EW012_UNIQUE_END" in x for x in rows),1)
            self.assertEqual(sum("EW012_DRAFT_MARKER" in x for x in rows),5)
            self.assertEqual(f["bytes"],p.stat().st_size)
            self.assertEqual(len(f["sha256"]),64)
    def test_cgroup_math(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            (p/"memory.stat").write_text("anon 1048576\nshmem 2097152\nfile 99999999\n")
            (p/"cgroup.procs").write_text("123\n")
            self.assertEqual(measure(p),3)
            (p/"cgroup.procs").write_text("")
            with self.assertRaises(Failed): measure(p)

if __name__=="__main__": unittest.main()
