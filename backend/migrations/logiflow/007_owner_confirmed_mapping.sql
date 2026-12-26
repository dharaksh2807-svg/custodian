-- Append the owner's explicit synthetic LogiFlow requirement without rewriting 006.
-- Activation follows all completed source windows and the previous contract version.
INSERT INTO data.mapping_contracts (
    contract_id, component_id, contract_version, authority_ref, valid_from,
    expected_mapping, canonical_manifest, expected_sha256
)
SELECT
    '4cf64f37-4100-4988-a73f-0c9457363c51', component_id, 'tracking-status-2',
    'custodian/source-contracts/tracking-status-2',
    greatest(
        valid_from + interval '1 microsecond',
        coalesce((SELECT max(bucket_end) FROM data.pipeline_runs), valid_from)
    ),
    expected_mapping, canonical_manifest, expected_sha256
FROM data.mapping_contracts
WHERE contract_id = 'dcefa724-13d2-40f2-b6b5-7845ee20473a';
