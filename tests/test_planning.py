from datetime import date,timedelta
from dataclasses import replace
import unittest
from openprocure.planning import Item,Demand,Receipt,plan,plan_all

TODAY=date(2026,1,1)
ITEM=Item("A","Material","Supplier","kg",100,5,4,.95,0,10)
def history(values):
    return [Demand("A",TODAY-timedelta(days=len(values)-i),q) for i,q in enumerate(values)]

class PlanningTests(unittest.TestCase):
    def test_constant_demand_schedule(self):
        r=plan(ITEM,history([10]*30),[],TODAY)
        self.assertEqual(r["forecast_daily"],10)
        self.assertEqual(r["safety_stock"],0)
        self.assertEqual(r["reorder_point"],50)
        self.assertEqual(r["first_risk"],TODAY+timedelta(days=10))
        self.assertEqual(r["order_date"],TODAY+timedelta(days=5))
        self.assertEqual(r["arrival_date"],r["first_risk"])
        self.assertEqual(r["order_quantity"],40)
    def test_safety_stock_formula(self):
        r=plan(ITEM,history([10,20]),[],TODAY)
        self.assertAlmostEqual(r["safety_stock"],1.64485362695*5**.5*50**.5,places=7)
    def test_receipt_prevents_shortage(self):
        r=plan(ITEM,history([10]*30),[Receipt("A",TODAY+timedelta(days=8),1000)],TODAY,horizon=30)
        self.assertEqual(r["status"],"Monitor")
        self.assertIsNone(r["order_date"])
    def test_late_receipt_does_not_hide_shortage(self):
        r=plan(replace(ITEM,on_hand=10),history([10]*30),[Receipt("A",TODAY+timedelta(days=10),1000)],TODAY)
        self.assertEqual(r["status"],"Expedite / review")
        self.assertEqual(r["stockout"],TODAY+timedelta(days=1))
        self.assertEqual(r["order_date"],TODAY)
    def test_minimum_and_lot(self):
        r=plan(replace(ITEM,minimum_order=75),history([10]*30),[],TODAY)
        self.assertEqual(r["order_quantity"],80)
    def test_window(self):
        r=plan(ITEM,history([10,10,30,30]),[],TODAY,window=2)
        self.assertEqual(r["forecast_daily"],30)
        self.assertEqual(r["history_days"],2)
    def test_zero_demand(self):
        r=plan(replace(ITEM,on_hand=0),history([0]*10),[],TODAY)
        self.assertEqual(r["status"],"Monitor")
    def test_invalid_data(self):
        for values in ([],[-1,3],[float("nan"),1]):
            with self.subTest(values=values),self.assertRaises(ValueError):
                plan(ITEM,history(values),[],TODAY)
    def test_gap_rejected(self):
        with self.assertRaises(ValueError):
            plan(ITEM,[Demand("A",TODAY-timedelta(days=3),1),Demand("A",TODAY-timedelta(days=1),1)],[],TODAY)
    def test_stale_history_rejected(self):
        with self.assertRaises(ValueError):
            plan(ITEM,[Demand("A",TODAY-timedelta(days=2),1)],[],TODAY)
    def test_unknown_and_duplicate_skus(self):
        with self.assertRaises(ValueError):
            plan_all([ITEM,ITEM],history([1]),[],TODAY)
        with self.assertRaises(ValueError):
            plan_all([ITEM],history([1]),[Receipt("B",TODAY,1)],TODAY)
    def test_invalid_service_and_past_receipt(self):
        with self.assertRaises(ValueError):
            plan(replace(ITEM,service_level=1),history([1]),[],TODAY)
        with self.assertRaises(ValueError):
            plan(ITEM,history([1]),[Receipt("A",TODAY-timedelta(days=1),1)],TODAY)
