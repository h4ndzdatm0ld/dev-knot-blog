"""Synthetic Terraform plan tests; no network, accounts or providers."""
import unittest
from validate_retirement_plan import HOSTING, DNS, Rejected, validate

ACCOUNT = "000000000000"
STATE = sorted(HOSTING | DNS | {'aws_route53_record.blog_cert["example.invalid"]'})


def fixture(scope="hosting"):
    return {
        "format_version": "1.2",
        "variables": {"retirement_expected_account_id": {"value": ACCOUNT}},
        "configuration": {"provider_config": {"aws": {"expressions": {
            "allowed_account_ids": {"references": ["var.retirement_expected_account_id"]}
        }}}},
        "resource_changes": [
            {"mode": "managed", "address": a,
             "change": {"actions": ["delete"] if scope == "full" or a in HOSTING else ["no-op"]}}
            for a in STATE
        ],
    }


class RetirementPlanTest(unittest.TestCase):
    def test_hosting_only(self):
        self.assertEqual(validate(fixture(), STATE, ACCOUNT, "hosting"), len(HOSTING))

    def test_full_with_dns_review(self):
        self.assertEqual(validate(fixture("full"), STATE, ACCOUNT, "full", True), len(STATE))

    def test_full_without_dns_review(self):
        with self.assertRaises(Rejected):
            validate(fixture("full"), STATE, ACCOUNT, "full")

    def test_account_mismatch(self):
        with self.assertRaises(Rejected):
            validate(fixture(), STATE, "111111111111", "hosting")

    def test_missing_provider_guard(self):
        plan = fixture()
        plan["configuration"] = {}
        with self.assertRaises(Rejected):
            validate(plan, STATE, ACCOUNT, "hosting")

    def test_scope_expansion_dns(self):
        with self.assertRaises(Rejected):
            validate(fixture("full"), STATE, ACCOUNT, "hosting")

    def test_unknown_state(self):
        with self.assertRaises(Rejected):
            validate(fixture(), STATE + ["aws_s3_bucket.other"], ACCOUNT, "hosting")

    def test_unknown_plan_resource(self):
        plan = fixture()
        plan["resource_changes"].append(
            {"mode": "managed", "address": "aws_s3_bucket.other", "change": {"actions": ["delete"]}}
        )
        with self.assertRaises(Rejected):
            validate(plan, STATE, ACCOUNT, "hosting")

    def test_create_update_replace(self):
        for actions in (["create"], ["update"], ["delete", "create"]):
            plan = fixture()
            plan["resource_changes"][0]["change"]["actions"] = actions
            with self.subTest(actions=actions), self.assertRaises(Rejected):
                validate(plan, STATE, ACCOUNT, "hosting")

    def test_missing_delete(self):
        plan = fixture()
        next(r for r in plan["resource_changes"] if r["address"] in HOSTING)["change"]["actions"] = ["no-op"]
        with self.assertRaises(Rejected):
            validate(plan, STATE, ACCOUNT, "hosting")

    def test_drift_or_incomplete(self):
        for field, value in (("resource_drift", [{}]), ("errored", True), ("deferred_changes", [{}])):
            plan = fixture()
            plan[field] = value
            with self.subTest(field=field), self.assertRaises(Rejected):
                validate(plan, STATE, ACCOUNT, "hosting")

    def test_incomplete_full(self):
        plan = fixture("full")
        plan["complete"] = False
        with self.assertRaises(Rejected):
            validate(plan, STATE, ACCOUNT, "full", True)

    def test_targeted_hosting_incomplete(self):
        plan = fixture()
        plan["complete"] = False
        self.assertEqual(validate(plan, STATE, ACCOUNT, "hosting"), len(HOSTING))

    def test_deposed_and_moved(self):
        for key in ("deposed", "previous_address"):
            plan = fixture()
            plan["resource_changes"][0][key] = "unknown"
            with self.subTest(key=key), self.assertRaises(Rejected):
                validate(plan, STATE, ACCOUNT, "hosting")


if __name__ == "__main__":
    unittest.main()
