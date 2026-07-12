import unittest

from recallgraph_ai.ingestion.sources import (
    CPSCRecallSource,
    NHTSARecallSource,
    OpenFDAEnforcementSource,
    configured_sources,
)


class SourceAdapterTests(unittest.TestCase):
    def test_configured_sources_are_public_and_named(self) -> None:
        specs = configured_sources()
        self.assertEqual([spec.name for spec in specs], ["cpsc", "openfda_food", "openfda_device", "nhtsa"])
        self.assertTrue(all(spec.auth_required is False for spec in specs))

    def test_cpsc_url_builder_adds_format(self) -> None:
        url = CPSCRecallSource().build_url(product_name="battery pack")
        self.assertIn("format=json", url)
        self.assertIn("ProductName=battery+pack", url)

    def test_openfda_validates_endpoint(self) -> None:
        with self.assertRaises(ValueError):
            OpenFDAEnforcementSource("invalid")

    def test_nhtsa_url_builder_uses_vehicle_fields(self) -> None:
        url = NHTSARecallSource().build_url(make="Example", model="Atlas", model_year=2025)
        self.assertIn("make=Example", url)
        self.assertIn("model=Atlas", url)
        self.assertIn("modelYear=2025", url)

    def test_nhtsa_normalizer_maps_vehicle_record(self) -> None:
        record = NHTSARecallSource().normalize_item(
            {
                "NHTSACampaignNumber": "DEMO-NHTSA-4001",
                "Manufacturer": "Example Motors",
                "Make": "Example Motors",
                "Model": "Atlas",
                "ModelYear": "2025",
                "Component": "BACK OVER PREVENTION",
                "ReportReceivedDate": "2025-07-18",
                "Summary": "Rearview camera display may fail.",
                "Consequence": "Reduced visibility can increase crash risk.",
                "Remedy": "Dealers will update software.",
            }
        )
        self.assertEqual(record.source, "nhtsa")
        self.assertEqual(record.source_id, "DEMO-NHTSA-4001")
        self.assertIn("2025 Example Motors Atlas", record.product_names)


if __name__ == "__main__":
    unittest.main()
