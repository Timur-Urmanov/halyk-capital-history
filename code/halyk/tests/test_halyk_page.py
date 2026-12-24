import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
from build_halyk_page import build_data, render, OUTPUT


class TestDashboard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = build_data()

    def test_generated_and_embedded_data(self):
        html = render()
        self.assertEqual(OUTPUT.read_text(encoding="utf-8"), html)
        embedded = re.search(r"const D=(.*?);\nconst \$=", html, re.S)
        self.assertIsNotNone(embedded)
        self.assertEqual(json.loads(embedded[1]), self.data)
        self.assertNotRegex(html, r"<script[^>]+src=")
        self.assertNotRegex(html, r"<link[^>]+rel=[\"']stylesheet")
        self.assertNotIn("/* SNAPSHOT_DATA */", html)

    def test_june_block_and_share_counts(self):
        d = self.data
        self.assertEqual([x["shares"] for x in d["share_count"]],
                         [32377737, 57432451, 70533075])
        self.assertEqual(d["deals"][0]["shares"], 25054714)
        self.assertAlmostEqual(d["deals"][0]["amount_m"], 4093.43917332)
        self.assertTrue(all(x["parties"] == "Стороны в биржевом обзоре не названы"
                            for x in d["deals"][:3]))

    def test_september_conditional_margin(self):
        d = self.data
        self.assertEqual(d["scenario"]["share_difference"], 13)
        self.assertAlmostEqual(d["scenario"]["gross_m"], 6234.3683941)
        self.assertAlmostEqual(d["scenario"]["issue_m"], 5862.551)
        self.assertAlmostEqual(d["scenario"]["remainder_m"], 371.8173941)

    def test_purchase_chain_and_register_views(self):
        d = self.data
        chain = {x["date"]: x for x in d["chain"]}
        self.assertEqual(len(d["chain"]), 14)
        ids = {c["id"] for c in d["claims"]}
        self.assertTrue(all(set(x["claims"]) <= ids for x in d["chain"]))
        # цена 20.11.2001 известна в долларах; тенге — меньшая из двух версий, помечена как неточная
        auction = chain["20.11.2001"]
        self.assertEqual(auction["amount_label"], "$41 млн")
        self.assertAlmostEqual(auction["amount_m"], 6090.55)
        self.assertFalse(auction["amount_sure"])
        self.assertIsNone(chain["12.2001"]["amount_m"])
        self.assertAlmostEqual(chain["10.12.1999"]["amount_m"], 1387.3)
        # два покупателя одного выпуска складываются; миллиарды переведены в миллионы
        self.assertAlmostEqual(chain["11.12.2002"]["amount_m"], 2000.0)
        self.assertAlmostEqual(chain["27.09.2004"]["amount_m"], 5900.0)
        self.assertIn("не названы", chain["11–12.2000"]["buyer"].lower())
        register = {h["id"] for h in d["history"]["hypotheses"]}
        shown = [i["id"] for t in d["overview"]["themes"] for i in t["items"]]
        self.assertEqual(len(shown), len(set(shown)))
        self.assertEqual(set(shown), register)
        self.assertEqual([c["id"] for c in d["alliance"]["components"]], ["K1", "K2", "K3", "K4", "K5"])
        valid = {s["id"] for s in d["sources"]}
        self.assertTrue(all(c["source"] in valid for c in d["alliance"]["components"] if c["source"]))

    def test_sources_and_ownership(self):
        d = self.data
        valid = {s["id"] for s in d["sources"]}
        for s in d["ownership"]["snapshots"]:
            self.assertAlmostEqual(sum(x["pct"] for x in s["rows"]), 100, places=1)
            self.assertIn(s["source"], valid)
        for group in d["state_groups"]:
            self.assertTrue(set(group["sources"]) <= valid)
        for deal in d["deals"]:
            self.assertIn(deal["source"], valid)
        for claim in d["claims"]:
            self.assertIn(claim["source"], valid)
        for sid in ("HSBK04M5", "ALMXFS04", "HSBK04C", "KASEW040921", "KASEW040629", "ALMXFS05"):
            self.assertIn(sid, valid)

    def test_public_support_nonoverlap(self):
        g = {x["id"]: x for x in self.data["state_groups"]}
        self.assertEqual(g["equity"]["amount_m"], 60000)
        self.assertEqual(g["deposit"]["amount_m"], 60000)
        self.assertEqual(g["deposit_return"]["amount_m"], 60000)
        self.assertEqual(g["options"]["amount_m"], 19981)
        ids = [i for x in g.values() for i in x["ids"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertNotIn("G03", ids)

    def test_context_matches_imported_snapshot(self):
        h = self.data["history"]
        for key, filename in (("summary", "summary"), ("hypotheses", "hypothesis_register")):
            expected = json.loads((ROOT/"data/history"/(filename+".json")).read_text(encoding="utf-8"))
            self.assertEqual(h[key], expected)
        self.assertEqual(h["deval"]["chain_complete"], 0)
        self.assertIn("relationGraph", render())

    def test_dormant_accounting_and_bonds_stay_separate(self):
        d = self.data["dormant"]
        self.assertEqual(d["profit_2002"]["pretax_excluding_writeback"], -1524890)
        self.assertEqual(d["total_repaid_kzt_thousand"], 629874)
        self.assertEqual(d["compensation"]["issue_kzt_thousand"], 12500000)
        self.assertEqual({h["id"] for h in d["hypotheses"]}, {"H-DORMANT", "H-COMP", "H-PREDEBT", "H-PENSION-AGENT", "H-GSEC-TAX", "H-FX-HEDGE", "H-TRADE-FUND", "H-NPF-FOUNDERS", "H-OIL-PROJECT", "H-OIL-NOTES", "H-POST-RESTRUCT", "H-OIL-BONDS", "H-NPC", "H-CARD-INFRA", "H-POST-REFINANCE", "H-NPC-STAKE", "H-NPC-COMPETITION", "H-DIANETLINE", "H-TELECOM", "H-VENTURE-JV", "H-ALMATY-VC", "H-ABG-TELECOM", "H-CAREER-NET", "H-KTC-PRIV", "H-KTC-VISOR", "H-KTC-CONTRACT", "H-KTC-HALYK-CREDIT", "H-NPF-SELF-HOLD", "H-NPF-COMMISSION", "H-NPF-2009-JUMP", "H-RP-LOANS-2002", "H-KTC-SPLIT", "H-RP-KMG-2002", "H-FX-RETAIL-SHARE", "H-NPF-PREF-2002", "H-NPF-2009-SWAP", "H-2009-PLACEMENT-PRICE", "H-RP-LATE-2001", "H-2009-RESALE", "H-NPF-2009-PREEMPT"})
        self.assertEqual(len(d["prepriv"]["links"]), 13)
        self.assertEqual(len(d["counterparties"]["links"]), 315)
        self.assertTrue(all(x["source"] in {s["id"] for s in self.data["sources"]} for x in d["counterparties"]["links"]))
        portfolio=d["counterparties"]["npf_portfolio"]
        self.assertEqual(portfolio["jump_2009"]["delta"],100334636)
        self.assertIsNone(portfolio["primary_2002"]["source_of_funds"])
        self.assertEqual(portfolio["snapshots"][-1]["holder"],"ЕНПФ")
        npc=d["counterparties"]["npc"]
        self.assertEqual([x["shares"] for x in npc["stakes"]],[27650,27650])
        self.assertEqual([x["capital_kzt_thousand"] for x in npc["stakes"]],[728250,1228250])
        self.assertEqual(len(npc["card_earnings_conflict"]),2)
        self.assertEqual(d["prepriv"]["fx"]["amount"],939991)
        refs = {s["id"] for s in self.data["sources"]}
        self.assertTrue(all(set(h["sources"]) <= refs for h in d["hypotheses"]))

    def test_step60_origin_perimeter(self):
        e=self.data["origins"]["early_capital"]
        c=e["consortium_perimeter"]
        self.assertEqual(len(self.data["origins"]["hypotheses"]), 212)
        self.assertIsNone(c["bid_payment_source"])
        self.assertIsNone(c["rakhimzhan"]["bidder_bin"])
        a=e["nelson"]["shareholder_advance"]
        self.assertEqual(a["opening_usd"]+a["interest_2003_usd"],a["offset_warrants_usd"])
        self.assertIsNone(a["payer"])

    def test_step61_mercury_panel(self):
        d=self.data
        m=d["origins"]["early_capital"]["mercury_trace"]
        self.assertEqual(m["debt"]["halyk_balance"],8030680)
        self.assertEqual(m["debt"]["delta"],3)
        self.assertIsNone(m["auction_contribution"])
        self.assertIsNone(m["lux"]["assets_value"])
        self.assertTrue(set(m["source_ids"]) <= {s["id"] for s in d["sources"]})
        self.assertEqual(len(d["ownership"]["snapshots"]),16)
        self.assertIn("mercuryTrace",render())

    def test_step62_family_and_caspian(self):
        m=self.data["origins"]["early_capital"]["mercury_trace"]
        self.assertEqual(m["family"]["yuri"],"Цхай Юрий Андреевич")
        self.assertEqual(m["debt"]["exact"]["total_kzt"],11927285000)
        self.assertTrue(m["debt"]["exact"]["rounded_delta_explained"])
        self.assertEqual(m["caspian"]["holdings"][-1]["pct"],5.9)
        self.assertIsNone(m["caspian"]["halyk_payment"])
        self.assertIn("Семейный и банковский контур",render())

    def test_step63_dostar(self):
        x=self.data["origins"]["early_capital"]["dostar"]
        h=x["hanwha"]
        self.assertEqual(h["capital_usd"],625000)
        self.assertEqual(h["foreign_recorded_usd"]+h["dostar_nominal_usd"],625000)
        self.assertIsNone(h["dostar_paid_usd"])
        self.assertIsNone(h["actual_privatization"])
        self.assertIsNone(x["registry"]["same_as_1995_partner"])
        self.assertEqual(x["bank"]["pct"],7.94)
        self.assertFalse(x["bank"]["reconciled"])
        self.assertFalse(x["market"]["contract_verified"])
        self.assertIsNone(x["pharma"]["price"])
        self.assertIn("dostarTrace",render())
        self.assertTrue(set(x["source_ids"]) <= {s["id"] for s in self.data["sources"]})

    def test_step69_nominee_roles(self):
        o=self.data["origins"]["early_capital"]["dostar"]
        t=o["temir_register"]; c=o["bank"]["register_trace"]
        self.assertEqual(t["dostar_shares"],t["march_nominee_shares"])
        self.assertIsNone(t["dostar_to_halyk_nominee"])
        self.assertIsNone(t["march_nominee_beneficiary"])
        self.assertEqual(c["march_halyk_role"],"номинальный держатель")
        self.assertEqual(c["march_halyk_shares"],754000)
        self.assertEqual(c["holder_role"],"акционер или номинальный держатель")
        self.assertTrue(set(t["source_ids"]) <= {s["id"] for s in self.data["sources"]})
        self.assertIn("Темирбанк · Достар-Капитал и номинальные счета",render())

    def test_step68_industrial_assets_and_credit(self):
        d=self.data["origins"]["early_capital"]["dostar"]
        a=d["agromash"]; k=d["kuat"]
        self.assertEqual(a["dbk_facility_usd"],20200000)
        self.assertIsNone(a["auction_price"])
        self.assertIsNone(a["dbk_disbursed"])
        self.assertEqual(k["credit_balance_kzt"],12349864000)
        self.assertIsNone(k["share_purchase_funding"])
        self.assertIsNone(k["halyk_funding"])
        self.assertIn("КУАТ · кредитный остаток 2004",render())

    def test_origins_are_not_cash(self):
        self.assertEqual(self.data["contributed_m"], 263.697)
        self.assertEqual(self.data["earnings"][0]["amount_m"], 7196.878)
        e=self.data["origins"]["early_capital"]
        self.assertEqual([x["other_assets_kzt_thousand"] for x in e["foreign_pairs"]],[1957198,2166995])
        self.assertTrue(all(x["other_assets_kzt_thousand"]==x["other_liabilities_kzt_thousand"] for x in e["foreign_pairs"]))
        self.assertIsNone(e["auction"]["payment_source"])
        self.assertIsNone(e["mmg"]["actual_contribution"])
        self.assertTrue(set(e["source_ids"]) <= {s["id"] for s in self.data["sources"]})



    def test_step64_dostar_contacts_and_assets(self):
        x=self.data["origins"]["early_capital"]["dostar"]
        self.assertEqual(x["network_2000"]["onion_tonnes"],1000)
        self.assertEqual(x["network_2000"]["karatal_agreements_usd"],1500000)
        self.assertIsNone(x["network_2000"]["actual_disbursement"])
        self.assertEqual(x["market"]["registration_to_candidate_days"],81)
        self.assertNotEqual(x["market"]["bin"],x["market"]["later_bin"])
        self.assertIsNone(x["market"]["fresh_market_shares"])
        self.assertEqual(x["ponds"]["fishery_list"],"2012-04-02")
        self.assertIsNone(x["ponds"]["privatization_date"])
        self.assertIsNone(x["ponds"]["water_title"])
        self.assertIn("Интервью сентября 2000",render())

    def test_step65_seven_rivers_dates(self):
        x=self.data["origins"]["early_capital"]["dostar"]["seven_rivers"]
        self.assertEqual(x["dostar_s_registration"],"1998-04-02")
        self.assertEqual(x["subscription_pct"],50)
        self.assertEqual(x["full_control"],"2013-06-28")
        self.assertEqual(x["voting_shares_decision"],801415)
        self.assertEqual([s["securities_transfer"] for s in x["sales"]],["2013-06-28","2013-06-10"])
        self.assertIsNone(x["buyer_funds"])
        self.assertTrue(all(s["price"] is None for s in x["sales"]))
        self.assertIn("Hanwha — Seven Rivers Capital — Freedom Finance",render())

    def test_step66_dostar_land_and_distinct_capital(self):
        x=self.data["origins"]["early_capital"]["dostar"]
        self.assertEqual(x["ponds"]["reported_resale_period"],"осень 2016")
        self.assertIsNone(x["ponds"]["land_act_number"])
        self.assertEqual(x["lg"]["lg_pct_1998"],100)
        self.assertIsNone(x["lg"]["dostar_receipts"])
        self.assertEqual(x["logycom"]["exit_contract_total_kzt"],1285457580)
        self.assertEqual(x["logycom"]["buyer"],"KS8 Holding B.V.")
        self.assertIsNone(x["logycom"]["exit_paid_kzt"])
        self.assertIn("Логиком · вход Caspian Group",render())

    def test_step67_nominee_and_pharma_inventory(self):
        x=self.data["origins"]["early_capital"]["dostar"]
        b=x["bank"]["register_trace"]; p=x["pharma"]
        self.assertEqual(b["halyk_shares"],754000)
        self.assertEqual(b["trade_volume_shares"]-b["halyk_shares"],637)
        self.assertIsNone(b["halyk_beneficial"])
        self.assertIsNone(b["trade_is_halyk_sale"])
        self.assertIsNone(b["auction_funding"])
        self.assertEqual(b["halyk_bonds_nominal_kzt"],288440000)
        self.assertEqual(p["license_date"],"2001-10-17")
        self.assertIsNone(p["trust_object"])
        self.assertIsNone(p["shvalov_identity"])
        self.assertIn("акционер или номинальный держатель",render())
        self.assertIn("Опись тендерной заявки",render())

if __name__ == "__main__":
    unittest.main()
