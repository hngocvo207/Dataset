-- Bước 6c (v0.5): cổng quy mô; thêm số seed hub theo lớp (D2) và số node chỉ vào qua mẫu của seed hub.
SELECT (SELECT COUNT(*) FROM `{P}.{DS}.seeds`) AS seeds,
       (SELECT COUNTIF(label = 1) FROM `{P}.{DS}.seeds`) AS pos_seeds,
       (SELECT COUNTIF(s.label = 1) FROM `{P}.{DS}.seeds` s JOIN `{P}.{DS}.addr_activity` a USING (address)
        WHERE a.deg > {HUB_DEG}) AS hub_seeds_pos,
       (SELECT COUNTIF(s.label IS NULL) FROM `{P}.{DS}.seeds` s JOIN `{P}.{DS}.addr_activity` a USING (address)
        WHERE a.deg > {HUB_DEG}) AS hub_seeds_unlabeled,
       {HUB_SEED_CAP} AS hub_seed_cap,
       (SELECT COUNT(*) FROM `{P}.{DS}.nodes_hop1`) AS nodes_hop1,
       (SELECT COUNTIF(via_hub_sample_only) FROM `{P}.{DS}.nodes_hop1`) AS nodes_hop1_hub_sample_only,
       (SELECT COUNT(*) FROM `{P}.{DS}.node_set`) AS nodes_total,
       {NODE_MAX} AS node_max;
