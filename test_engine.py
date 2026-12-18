import json
from pathlib import Path
import unittest

from engine import D, Study, bs, calls, evaluate, fx, implied, inverse, session


class Acceptance(unittest.TestCase):
    def test_T01(self):
        self.assertEqual(fx(D('1.1000'), D('1.1002'),100000),(-20,2,10))

    def test_T02(self):
        for i in range(9000,12001):
            s = D(i)/100
            self.assertEqual(calls(s), min(750,max(-250,i-10250)))

    def test_T03(self):
        c,p = bs(100,100,1,.05,.2)
        self.assertAlmostEqual(c,10.4506,delta=.0001)
        self.assertAlmostEqual(p,5.5735,delta=.0001)
        self.assertAlmostEqual(c-p,4.87705755)
        self.assertAlmostEqual(implied(c,100,100,1,.05),.2)

    def test_T04(self):
        ticket = dict(lots=1,fee=0)
        data = Study(FX=ticket,OPT=ticket,BTC=dict(lots=1,fee=40),
                     funding=12,shock=-10,basis=0)
        r = evaluate(data)
        self.assertEqual(r["BTC"][0]["unit"],dict(spot="1000",perp="-880",funding="12",frais="-40"))
        for row in r["BTC"]:
            self.assertEqual(row["usd"],"92.00")
        self.assertEqual(r["total"][0]["usd"],"322.00")
        data.basis = D(100)
        self.assertEqual(evaluate(data)["BTC"][1]["usd"],"-8.00")

    def test_T05(self):
        for sign in (-1,1):
            profit = inverse(sign*10000,50000,55000)
            self.assertAlmostEqual(float(profit),sign*.01818182)
            self.assertAlmostEqual(float(profit*55000),sign*1000)

    def test_registry(self):
        registry = json.loads(Path("web/registry.json").read_text())
        self.assertEqual(set(registry),{f"{k}{i:02}" for k,n in
            zip(["OP","OF","ST","VO","ML","PR"],[24,31,15,15,15,14]) for i in range(1,n+1)})
        self.assertEqual(session(),session())


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.csv = Path('web/example.csv').read_text()

    def test_execution(self):
        from replay import replay
        r = replay(self.csv,D('0.50'))
        self.assertEqual(r,replay(self.csv,D('0.50')))
        self.assertEqual([x['execution'] for x in r['rows']], [None,None,'104',None,None,'107'])
        self.assertEqual(r['rows'][-1]['pnl'],'2.00')
        self.assertEqual(r['rows'][:-1],replay(self.csv.replace('107,108','1,2'),D('.50'))['rows'][:-1])

    def test_T08_close_only(self):
        from replay import replay
        r = replay('utc,close\n2025-01-01T10:00Z,100',D(0))
        self.assertFalse(r['depth'] or r['sided_volume'] or r['quotes'])
        self.assertIsNone(r['rows'][0]['pnl'])

    def test_quality(self):
        from replay import replay
        for bad in ['100,99','NaN,100','-1,2','1']:
            with self.assertRaises(ValueError):
                replay(self.csv.replace('100,101',bad),D(0))
        with self.assertRaises(ValueError):
            replay(self.csv.replace('12:01','12:00'),D(0))
