import hashlib
import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_pinned_fixture_hashes() -> None:
    assert _sha256(DATA_DIR / "marrvel" / "test_cases.json") == (
        "1ad7295ba181f92f3fc11320e8f7250a7400af6f48ac6f00c84bd56ff55b870e"
    )
    assert _sha256(DATA_DIR / "genehop" / "genehop.json") == (
        "99c3a955801ca40f47cb69f638a87c0f3b53dc6427423bf4fd33cf355c0bfb92"
    )
    assert _sha256(DATA_DIR / "geneturing" / "geneturing.json") == (
        "c9687cea4c7651722919fbdfda4c5c1f3b3538d5224278de00c8e6a8742ba06b"
    )
    assert _sha256(DATA_DIR / "biomni" / "patient_gene_detection.json") == (
        "487217506c5b09ca4716092d4b633f90b92858d9e66934cc573559200efbf03d"
    )


def test_marrvel_compatibility_manifest_is_ordered_unique_and_complete() -> None:
    manifest_path = DATA_DIR / "marrvel" / "compatible_ids.json"
    manifest = json.loads(manifest_path.read_text())

    indexes = [item["index"] for item in manifest]
    assert len(manifest) == 26
    assert indexes == sorted(indexes)
    assert len(indexes) == len(set(indexes))
    assert indexes == sorted(EXPECTED_REASONS)
    assert all(
        set(item) == {"index", "reason"}
        and isinstance(item["index"], int)
        and isinstance(item["reason"], str)
        and item["reason"].strip()
        for item in manifest
    )
    assert {item["index"]: item["reason"] for item in manifest} == EXPECTED_REASONS


EXPECTED_REASONS = {
    0: "VEP transcript variant lookup returns the associated gene.",
    1: "VEP transcript variant lookup returns the protein consequence.",
    6: "CADD annotation returns a PHRED score.",
    8: "REVEL annotation returns a pathogenicity prediction.",
    9: "PolyPhen annotation returns a protein-impact prediction.",
    13: "gnomAD lookup checks a genomic variant for population presence.",
    14: "gnomAD lookup supports hg19 coordinate conversion before checking population presence.",
    22: "GTEx expression lookup identifies the tissue with highest expression.",
    23: "UniProt feature lookup returns the protein domain.",
    31: "HPO search returns phenotype terms for a text query.",
    33: "UniProt identifier lookup returns the accession and protein name.",
    38: "PubMed Central lookup returns an article abstract by PMCID.",
    39: "PubMed Central lookup returns full article text by PMCID.",
    40: "PubMed Central article content supports table counting by PMID.",
    41: "PubMed Central article content returns figure captions by PMCID.",
    43: "STRING interaction lookup confirms an existing protein interaction.",
    44: "STRING interaction lookup confirms an absent protein interaction.",
    45: "Gene-disease association lookup confirms a positive association.",
    46: "Gene-disease association lookup confirms a negative association.",
    47: "Gene-disease association lookup confirms another positive association.",
    48: "HGNC lookup returns aliases for an approved gene symbol.",
    49: "HGNC lookup confirms an existing gene alias.",
    50: "HGNC lookup confirms a non-alias is absent.",
    51: "HGNC lookup returns an approved full gene name from a symbol.",
    52: "HGNC lookup returns another approved full gene name from a symbol.",
    53: "HGNC lookup resolves an Ensembl identifier to its approved gene name.",
}
